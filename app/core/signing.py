import base64
import hashlib
import hmac
import os
from typing import Dict, Optional

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    _HAS_ED25519 = True
except Exception:
    _HAS_ED25519 = False


class OfficerSigner:
    """
    Officer cryptographic signer supporting Ed25519 and HMAC-SHA256.
    Never embeds hardcoded production secrets:
    - Uses FORENSIX_ED25519_PRIVATE_KEY_HEX when configured -> key_mode='ENV_KEY'.
    - Else uses FORENSIX_HMAC_SECRET when configured -> key_mode='ENV_KEY'.
    - Else generates an in-memory ephemeral key explicitly tagged key_mode='DEV_EPHEMERAL'.
    """

    def __init__(
        self,
        ed25519_private_key_hex: Optional[str] = None,
        hmac_secret: Optional[str] = None,
    ):
        self._ed_priv = None
        self._ed_pub = None
        self._hmac_key: Optional[bytes] = None
        self.algorithm: str = "HMAC-SHA256"
        self.key_mode: str = "DEV_EPHEMERAL"
        self.public_key_hex: Optional[str] = None

        env_ed = ed25519_private_key_hex or os.getenv("FORENSIX_ED25519_PRIVATE_KEY_HEX")
        env_hmac = hmac_secret or os.getenv("FORENSIX_HMAC_SECRET")

        if env_ed and _HAS_ED25519:
            self._ed_priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(env_ed.strip()))
            self._ed_pub = self._ed_priv.public_key()
            self.algorithm = "Ed25519"
            self.key_mode = "ENV_KEY"
            self.public_key_hex = self._ed_pub.public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        elif env_hmac:
            self._hmac_key = env_hmac.encode("utf-8")
            self.algorithm = "HMAC-SHA256"
            self.key_mode = "ENV_KEY"
            self.public_key_hex = None
        elif _HAS_ED25519:
            self._ed_priv = Ed25519PrivateKey.generate()
            self._ed_pub = self._ed_priv.public_key()
            self.algorithm = "Ed25519"
            self.key_mode = "DEV_EPHEMERAL"
            self.public_key_hex = self._ed_pub.public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        else:
            self._hmac_key = os.urandom(32)
            self.algorithm = "HMAC-SHA256"
            self.key_mode = "DEV_EPHEMERAL"
            self.public_key_hex = None

    def sign(self, message: bytes) -> Dict[str, Optional[str]]:
        if self._ed_priv is not None:
            sig = self._ed_priv.sign(message)
        else:
            sig = hmac.new(self._hmac_key or b"", message, hashlib.sha256).digest()
        return {
            "signature_alg": self.algorithm,
            "signature_b64": base64.b64encode(sig).decode("ascii"),
            "key_mode": self.key_mode,
            "public_key_hex": self.public_key_hex,
        }

    def verify(
        self,
        message: bytes,
        signature_b64: str,
        signature_alg: str,
        public_key_hex: Optional[str] = None,
    ) -> bool:
        try:
            sig = base64.b64decode(signature_b64.encode("ascii"))
        except Exception:
            return False

        if signature_alg == "Ed25519" and _HAS_ED25519:
            try:
                if public_key_hex:
                    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
                elif self._ed_pub is not None:
                    pub = self._ed_pub
                else:
                    return False
                pub.verify(sig, message)
                return True
            except Exception:
                return False

        if signature_alg == "HMAC-SHA256" and self._hmac_key is not None:
            expected = hmac.new(self._hmac_key, message, hashlib.sha256).digest()
            return hmac.compare_digest(expected, sig)

        return False
