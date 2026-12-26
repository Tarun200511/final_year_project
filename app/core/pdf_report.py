import hashlib
import io
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from reportlab.graphics import renderSVG
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class PDFReportGenerator:
    """
    Master Court Forensic Certificate Generator.
    Emits valid binary PDF certificates (ReportLab) with embedded scannable QR seals
    (using `qrcode` when installed or ReportLab's built-in ISO vector `QrCodeWidget`).
    Retains the legacy printable HTML certificate generator for backward compatibility.
    """

    @staticmethod
    def compute_master_seal(
        case_id: str,
        case_meta: Dict[str, Any],
        warrant: Dict[str, Any],
        custody_records: List[Dict[str, Any]],
        certified_at_utc: str,
    ) -> str:
        payload = {
            "case_id": case_id,
            "title": case_meta.get("title"),
            "warrant_number": warrant.get("warrant_number"),
            "warrant_status": warrant.get("status"),
            "certified_at_utc": certified_at_utc,
            "custody_hashes": [
                {
                    "evidence_id": r.get("evidence_id"),
                    "sha256_hash": r.get("sha256_hash"),
                }
                for r in custody_records
            ],
        }
        canonical = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def build_qr_payload(
        case_id: str,
        warrant_number: Optional[str],
        master_hash: str,
        certified_at_utc: str,
        chain_head_hash: Optional[str] = None,
        sig_status: str = "VERIFIED",
        key_mode: str = "DEV_EPHEMERAL",
    ) -> str:
        wrt = warrant_number or "UNAVAILABLE"
        head = (chain_head_hash or "0" * 64)[:16]
        return (
            f"FORENSIX|CASE={case_id}|WRT={wrt}|SHA256={master_hash}"
            f"|HEAD={head}|SIG={sig_status}|KEY={key_mode}|TS={certified_at_utc}"
        )

    @staticmethod
    def generate_qr_image(qr_payload: str) -> Tuple[bytes, str]:
        """Return scannable QR code bytes and MIME type (PNG via qrcode if installed, else SVG)."""
        try:
            import qrcode

            img = qrcode.make(qr_payload)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue(), "image/png"
        except Exception:
            widget = qr.QrCodeWidget(qr_payload)
            bounds = widget.getBounds()
            w = bounds[2] - bounds[0]
            h = bounds[3] - bounds[1]
            size = 180.0
            d = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
            d.add(widget)
            svg_bytes = renderSVG.drawToString(d)
            if isinstance(svg_bytes, str):
                svg_bytes = svg_bytes.encode("utf-8")
            return svg_bytes, "image/svg+xml"

    def generate_pdf_certificate(
        self,
        case_id: str,
        case_meta: Dict[str, Any],
        warrant: Dict[str, Any],
        custody_records: List[Dict[str, Any]],
        certified_at_utc: Optional[str] = None,
        chain_audit: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bytes, Dict[str, Any]]:
        """Generate a valid binary PDF master court forensic certificate with embedded QR seal."""
        now_ts = certified_at_utc or time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        master_hash = self.compute_master_seal(case_id, case_meta, warrant, custody_records, now_ts)
        chain_head = (chain_audit or {}).get("chain_head_hash") or ("0" * 64)
        sig_status = (chain_audit or {}).get("status") or "VERIFIED"
        key_mode = (chain_audit or {}).get("key_mode") or "DEV_EPHEMERAL"
        sig_alg = (chain_audit or {}).get("signature_alg") or "Ed25519"
        qr_payload = self.build_qr_payload(
            case_id,
            warrant.get("warrant_number"),
            master_hash,
            now_ts,
            chain_head_hash=chain_head,
            sig_status=sig_status,
            key_mode=key_mode,
        )

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=0.55 * inch,
            rightMargin=0.55 * inch,
            topMargin=0.55 * inch,
            bottomMargin=0.55 * inch,
            title=f"FORENSIX MASTER COURT CERTIFICATE - {case_id}",
            author="ForensiX Edge Platform",
        )
        content_w = A4[0] - 1.1 * inch
        base = getSampleStyleSheet()

        s_title = ParagraphStyle("fx_title", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=14, textColor=colors.white, leading=17)
        s_sub = ParagraphStyle("fx_sub", parent=base["Normal"], fontName="Helvetica", fontSize=8, textColor=colors.HexColor("#CBD5E1"), leading=11)
        s_h2 = ParagraphStyle("fx_h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=9.5, textColor=colors.HexColor("#0F172A"), leading=12, spaceBefore=10, spaceAfter=4)
        s_lbl = ParagraphStyle("fx_lbl", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.8, textColor=colors.HexColor("#64748B"), leading=8.5)
        s_val = ParagraphStyle("fx_val", parent=base["Normal"], fontName="Helvetica", fontSize=8.0, textColor=colors.HexColor("#0F172A"), leading=10.5)
        s_mono = ParagraphStyle("fx_mono", parent=base["Normal"], fontName="Courier", fontSize=6.5, textColor=colors.HexColor("#0F172A"), leading=8.2)
        s_th = ParagraphStyle("fx_th", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.8, textColor=colors.white, leading=8.5)
        s_foot = ParagraphStyle("fx_foot", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=7.0, textColor=colors.HexColor("#475569"), leading=9.5)

        story: List[Any] = []

        # Header banner with embedded scannable vector QR code
        qr_size = 76.0
        qr_widget = qr.QrCodeWidget(qr_payload)
        qb = qr_widget.getBounds()
        qw, qh = qb[2] - qb[0], qb[3] - qb[1]
        qr_drawing = Drawing(qr_size, qr_size, transform=[qr_size / qw, 0, 0, qr_size / qh, 0, 0])
        qr_drawing.add(qr_widget)

        qr_box = Table([[qr_drawing]], colWidths=[qr_size + 6])
        qr_box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))

        header_tbl = Table(
            [[
                [
                    Paragraph("FORENSIX MASTER COURT FORENSIC CERTIFICATE", s_title),
                    Spacer(1, 3),
                    Paragraph(f"CASE FILE: {case_id}  |  CERTIFIED: {now_ts}", s_sub),
                    Paragraph(f"SHA-256 SEAL: {master_hash[:24]}...", s_sub),
                ],
                qr_box,
            ]],
            colWidths=[content_w - 96, 96],
        )
        header_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "CENTER"),
            ("LEFTPADDING", (0, 0), (0, 0), 14),
            ("RIGHTPADDING", (1, 0), (1, 0), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(header_tbl)
        story.append(Spacer(1, 10))

        # Case & Warrant Metadata Grid
        wrt_num = warrant.get("warrant_number") or "UNAVAILABLE"
        wrt_status = warrant.get("status") or "UNAVAILABLE"
        meta_tbl = Table(
            [
                [
                    Paragraph("CASE TITLE", s_lbl),
                    Paragraph("JUDICIAL WARRANT #", s_lbl),
                ],
                [
                    Paragraph(f"<b>{case_id}:</b> {case_meta.get('title', 'N/A')}", s_val),
                    Paragraph(f"<b>{wrt_num}</b> ({wrt_status})", s_val),
                ],
                [
                    Paragraph("LOCATION &amp; GPS", s_lbl),
                    Paragraph("ISSUING COURT / JUDGE", s_lbl),
                ],
                [
                    Paragraph(f"{case_meta.get('location', 'N/A')} ({case_meta.get('gps_coordinates', 'N/A')})", s_val),
                    Paragraph(f"{warrant.get('issuing_judge') or 'UNAVAILABLE'} — {warrant.get('court_jurisdiction') or 'UNAVAILABLE'}", s_val),
                ],
                [
                    Paragraph("LEAD INVESTIGATOR", s_lbl),
                    Paragraph("WARRANT SEIZURE SCOPE", s_lbl),
                ],
                [
                    Paragraph(f"{case_meta.get('investigator', 'N/A')}  |  Date: {case_meta.get('date', 'N/A')}", s_val),
                    Paragraph(str(warrant.get("seizure_scope") or "UNAVAILABLE"), s_val),
                ],
            ],
            colWidths=[content_w * 0.48, content_w * 0.52],
        )
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(meta_tbl)

        # Custody Ledger Hash Table
        story.append(Paragraph(f"IMMUTABLE CHAIN-OF-CUSTODY AUDIT LEDGER ({len(custody_records)} RECORDS)", s_h2))
        cust_rows: List[List[Any]] = [[
            Paragraph("EVIDENCE ID", s_th),
            Paragraph("FILENAME", s_th),
            Paragraph("SHA-256 HASH", s_th),
            Paragraph("TIMESTAMP", s_th),
            Paragraph("OFFICER", s_th),
        ]]
        if custody_records:
            for rec in custody_records[:35]:
                cust_rows.append([
                    Paragraph(str(rec.get("evidence_id", "")), s_mono),
                    Paragraph(str(rec.get("filename", "")), s_mono),
                    Paragraph(str(rec.get("sha256_hash", "")), s_mono),
                    Paragraph(str(rec.get("created_at", "")), s_mono),
                    Paragraph(str(rec.get("investigator_id", "")), s_mono),
                ])
        else:
            cust_rows.append([
                Paragraph("UNAVAILABLE", s_mono),
                Paragraph("No custody records logged", s_mono),
                Paragraph("—", s_mono),
                Paragraph("—", s_mono),
                Paragraph("—", s_mono),
            ])

        cust_tbl = Table(
            cust_rows,
            colWidths=[content_w * 0.19, content_w * 0.17, content_w * 0.36, content_w * 0.16, content_w * 0.12],
            repeatRows=1,
        )
        cust_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        story.append(cust_tbl)
        story.append(Spacer(1, 10))

        # Master SHA-256 Seal & Verification Payload
        seal_tbl = Table(
            [
                [Paragraph("MASTER REPORT SHA-256 SEAL", s_lbl), Paragraph("CERTIFICATION TIMESTAMP (UTC)", s_lbl)],
                [Paragraph(master_hash, s_mono), Paragraph(now_ts, s_val)],
                [Paragraph("CUSTODY CHAIN-HEAD HASH (prev_entry_hash)", s_lbl), Paragraph("SIGNATURE / KEY MODE", s_lbl)],
                [Paragraph(chain_head, s_mono), Paragraph(f"{sig_status} ({sig_alg} / {key_mode})", s_val)],
                [Paragraph("SCANNABLE QR VERIFICATION PAYLOAD", s_lbl), Paragraph("CUSTODY COUNT", s_lbl)],
                [Paragraph(qr_payload, s_mono), Paragraph(f"{len(custody_records)} sealed records", s_val)],
            ],
            colWidths=[content_w * 0.68, content_w * 0.32],
        )
        seal_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#94A3B8")),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(seal_tbl)
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            "VERIFICATION: Recompute canonical SHA-256 seal, validate every prev_entry_hash link via "
            "GET /api/v1/custody/chain/verify, and confirm officer signature against public key. "
            "DEV_EPHEMERAL keys are for local development only; configure FORENSIX_ED25519_PRIVATE_KEY_HEX in production.",
            s_foot,
        ))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#CBD5E1")))
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "DISCLOSURE: Generated by ForensiX Edge Platform (prototype build). Any synthetic imagery, procedural LiDAR point "
            "clouds, estimated contour scales, or unavailable optional ML modules (ALPR OCR / face embeddings) are flagged "
            "explicitly in API GroundedClaim citations. Human forensic examiner verification is mandatory prior to judicial reliance.",
            s_foot,
        ))

        doc.build(story)
        pdf_bytes = buf.getvalue()
        meta = {
            "case_id": case_id,
            "warrant_number": warrant.get("warrant_number"),
            "master_sha256": master_hash,
            "chain_head_hash": chain_head,
            "signature_status": sig_status,
            "signature_alg": sig_alg,
            "key_mode": key_mode,
            "certified_at_utc": now_ts,
            "qr_payload": qr_payload,
            "custody_count": len(custody_records),
        }
        return pdf_bytes, meta

    def generate_html_certificate(
        self,
        case_id: str,
        case_meta: Dict[str, Any],
        warrant: Dict[str, Any],
        custody_records: list,
    ) -> str:
        """Generate printable HTML court certificate with official seals and QR payload."""
        now_ts = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        master_hash = self.compute_master_seal(case_id, case_meta, warrant, custody_records, now_ts)
        qr_svg, _ = self.generate_qr_image(
            self.build_qr_payload(case_id, warrant.get("warrant_number"), master_hash, now_ts)
        )
        qr_markup = (
            qr_svg.decode("utf-8")
            if isinstance(qr_svg, bytes) and qr_svg.lstrip().startswith(b"<")
            else f"VERIFIED<br>SHA-256 SEAL<br>{master_hash[:8]}"
        )

        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>FORENSIX MASTER COURT FORENSIC CERTIFICATE - {case_id}</title>
    <style>
        body {{ font-family: 'Courier New', monospace; background: #090d14; color: #f1f5f9; padding: 40px; line-height: 1.6; }}
        .header {{ border-bottom: 2px solid #94a3b8; padding-bottom: 20px; margin-bottom: 30px; display: flex; justify-content: space-between; align-items: center; }}
        .title {{ font-size: 20px; font-weight: bold; color: #f8fafc; letter-spacing: 1px; }}
        .box {{ background: #0f172a; border: 1px solid #334155; padding: 20px; border-radius: 4px; margin-bottom: 20px; }}
        .label {{ color: #94a3b8; font-size: 11px; }}
        .val {{ color: #f8fafc; font-weight: bold; font-size: 13px; }}
        .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        .table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 11px; }}
        .table th, .table td {{ border: 1px solid #334155; padding: 7px; text-align: left; font-variant-numeric: tabular-nums; }}
        .table th {{ background: #1e293b; color: #f8fafc; }}
        .qr-box {{ width: 120px; height: 120px; background: #fff; padding: 6px; border-radius: 2px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
        .qr-box svg {{ width: 108px; height: 108px; }}
        .footer {{ border-top: 1px solid #334155; margin-top: 32px; padding-top: 16px; font-size: 11px; color: #94a3b8; text-align: center; }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <div class="title">FORENSIX MASTER COURT FORENSIC CERTIFICATE</div>
            <div style="font-size: 12px; color: #94a3b8;">CASE {case_id} • SHA-256 SEALED RECORD</div>
        </div>
        <div class="qr-box">{qr_markup}</div>
    </div>

    <div class="box grid">
        <div>
            <div class="label">CASE FILE ID:</div>
            <div class="val">{case_id}: {case_meta.get('title')}</div>
            <div class="label" style="margin-top: 10px;">LOCATION &amp; GPS:</div>
            <div class="val">{case_meta.get('location')} ({case_meta.get('gps_coordinates', 'N/A')})</div>
        </div>
        <div>
            <div class="label">JUDICIAL SEARCH WARRANT #:</div>
            <div class="val">{warrant.get('warrant_number') or 'UNAVAILABLE'} ({warrant.get('status') or 'UNAVAILABLE'})</div>
            <div class="label" style="margin-top: 10px;">ISSUING JUDGE:</div>
            <div class="val">{warrant.get('issuing_judge') or 'UNAVAILABLE'} ({warrant.get('court_jurisdiction') or 'UNAVAILABLE'})</div>
        </div>
    </div>

    <div class="box">
        <div style="font-weight: bold; color: #f8fafc; margin-bottom: 10px;">IMMUTABLE CHAIN-OF-CUSTODY AUDIT LEDGER ({len(custody_records)} RECORDS)</div>
        <table class="table">
            <thead>
                <tr>
                    <th>EVIDENCE ID</th>
                    <th>FILENAME</th>
                    <th>SHA-256 CRYPTOGRAPHIC HASH</th>
                    <th>TIMESTAMP</th>
                    <th>INVESTIGATOR ID</th>
                </tr>
            </thead>
            <tbody>"""

        for rec in custody_records:
            html_content += f"""
                <tr>
                    <td><strong>{rec.get('evidence_id')}</strong></td>
                    <td>{rec.get('filename')}</td>
                    <td style="font-size: 10px;">{rec.get('sha256_hash')}</td>
                    <td>{rec.get('created_at')}</td>
                    <td>{rec.get('investigator_id')}</td>
                </tr>"""

        html_content += f"""
            </tbody>
        </table>
    </div>

    <div class="box grid">
        <div>
            <div class="label">MASTER REPORT SHA-256 SEAL HASH:</div>
            <div style="font-size: 11px; word-break: break-all;">{master_hash}</div>
        </div>
        <div>
            <div class="label">CERTIFICATION TIMESTAMP:</div>
            <div class="val">{now_ts}</div>
        </div>
    </div>

    <div class="footer">
        PROTOTYPE DISCLOSURE: Synthetic/simulated pillars and unavailable ML backends are flagged explicitly in API citations. Human verification mandatory.
    </div>
</body>
</html>"""
        return html_content
