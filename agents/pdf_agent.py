"""
Agent 9: PDF Generation Agent
Produces completed, formatted PDF forms using reportlab/fpdf2.
"""

import os
import io
from datetime import datetime


class PDFGenerationAgent:
    """Agent that generates completed PDF forms."""
    
    def __init__(self):
        self.name = "PDF Generation Agent"
    
    def generate_pdf(self, form_config: dict, form_data: dict, output_path: str = None) -> bytes:
        """
        Generate a completed PDF form.
        
        Returns:
            bytes of the PDF file
        """
        print(f"[{self.name}] Generating PDF for {form_config.get('form_name', 'form')}")
        
        try:
            return self._generate_with_reportlab(form_config, form_data)
        except ImportError:
            try:
                return self._generate_with_fpdf(form_config, form_data)
            except ImportError:
                return self._generate_text_fallback(form_config, form_data)
    
    def _generate_with_reportlab(self, form_config: dict, form_data: dict) -> bytes:
        """Generate PDF using ReportLab."""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.lib.colors import HexColor, white, black
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20*mm,
            leftMargin=20*mm,
            topMargin=20*mm,
            bottomMargin=20*mm
        )
        
        # Colors
        navy = HexColor("#1a2744")
        gold = HexColor("#c8a84b")
        light_blue = HexColor("#e8edf5")
        mid_gray = HexColor("#6b7280")
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'title', parent=styles['Title'],
            fontSize=18, textColor=white,
            alignment=TA_CENTER, fontName='Helvetica-Bold',
            spaceAfter=0
        )
        subtitle_style = ParagraphStyle(
            'subtitle', parent=styles['Normal'],
            fontSize=10, textColor=HexColor("#d4a853"),
            alignment=TA_CENTER, fontName='Helvetica',
            spaceAfter=0
        )
        field_label_style = ParagraphStyle(
            'field_label', parent=styles['Normal'],
            fontSize=8, textColor=mid_gray,
            fontName='Helvetica-Bold', spaceBefore=2
        )
        field_value_style = ParagraphStyle(
            'field_value', parent=styles['Normal'],
            fontSize=11, textColor=navy,
            fontName='Helvetica', spaceBefore=1
        )
        section_header_style = ParagraphStyle(
            'section_header', parent=styles['Normal'],
            fontSize=10, textColor=white,
            fontName='Helvetica-Bold',
            backColor=navy, leftIndent=-5
        )
        
        story = []
        
        # Header Banner
        form_name = form_config.get("form_name", "Government Certificate")
        authority = form_config.get("issuing_authority", "Government of India")
        
        header_data = [[
            Paragraph(f"🏛️ {form_name}", title_style),
        ]]
        header_table = Table(header_data, colWidths=[170*mm])
        header_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), navy),
            ('PADDING', (0, 0), (-1, -1), 12),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(header_table)
        
        # Authority sub-header
        authority_data = [[Paragraph(f"Issued by: {authority} | Government of India", subtitle_style)]]
        auth_table = Table(authority_data, colWidths=[170*mm])
        auth_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), HexColor("#2d3d6e")),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(auth_table)
        story.append(Spacer(1, 8*mm))
        
        # Application details row
        app_no = f"CA-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        date_str = datetime.now().strftime("%d %B %Y")
        
        meta_data = [
            [
                Paragraph(f"<b>Application No:</b> {app_no}", styles['Normal']),
                Paragraph(f"<b>Date:</b> {date_str}", styles['Normal'])
            ]
        ]
        meta_table = Table(meta_data, colWidths=[85*mm, 85*mm])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), light_blue),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor("#c5cfe0")),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 6*mm))
        
        # Group fields into sections
        sections = self._group_fields(form_config, form_data)
        
        for section_name, fields in sections.items():
            # Section header
            section_data = [[Paragraph(f"  {section_name.upper()}", section_header_style)]]
            section_header_table = Table(section_data, colWidths=[170*mm])
            section_header_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), navy),
                ('PADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(section_header_table)
            story.append(Spacer(1, 2*mm))
            
            # Fields in 2-column layout
            field_pairs = []
            for i in range(0, len(fields), 2):
                pair = []
                for j in range(2):
                    if i + j < len(fields):
                        field = fields[i + j]
                        value = form_data.get(field["id"], "—")
                        if not value or str(value).strip() in ("", "null", "None"):
                            value = "—"
                        
                        # Format special fields
                        if field["id"] == "annual_income" and value and value != "—":
                            try:
                                value = f"₹{int(value):,}"
                            except Exception:
                                pass
                        elif field["id"] == "aadhaar_number" and value and len(str(value)) == 12:
                            v = str(value)
                            value = f"{v[:4]} {v[4:8]} {v[8:]}"
                        
                        cell_content = [
                            Paragraph(field["label"], field_label_style),
                            Paragraph(str(value), field_value_style)
                        ]
                    else:
                        cell_content = [Paragraph("", field_label_style)]
                    
                    pair.append(cell_content)
                field_pairs.append(pair)
            
            if field_pairs:
                fields_table = Table(field_pairs, colWidths=[83*mm, 83*mm], rowHeights=None)
                fields_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('PADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.3, HexColor("#dde3ef")),
                    ('BACKGROUND', (0, 0), (-1, -1), white),
                    ('ROWBACKGROUNDS', (0, 0), (-1, -1), [white, light_blue]),
                ]))
                story.append(fields_table)
            
            story.append(Spacer(1, 5*mm))
        
        # Declaration box
        story.append(HRFlowable(width="100%", thickness=1, color=gold))
        story.append(Spacer(1, 3*mm))
        
        declaration = Paragraph(
            "<b>DECLARATION:</b> I hereby declare that all the information provided above is true and correct "
            "to the best of my knowledge. I understand that providing false information is a punishable offense.",
            styles['Normal']
        )
        story.append(declaration)
        story.append(Spacer(1, 8*mm))
        
        # Signature section
        sig_data = [
            [
                Paragraph("Applicant's Signature", field_label_style),
                Paragraph("", field_label_style),
                Paragraph("Office Seal & Signature", field_label_style)
            ],
            [
                Paragraph("_____________________", styles['Normal']),
                Paragraph("", styles['Normal']),
                Paragraph("_____________________", styles['Normal'])
            ],
            [
                Paragraph(form_data.get("name", ""), styles['Normal']),
                Paragraph("", styles['Normal']),
                Paragraph(authority, field_label_style)
            ]
        ]
        sig_table = Table(sig_data, colWidths=[55*mm, 60*mm, 55*mm])
        sig_table.setStyle(TableStyle([
            ('PADDING', (0, 0), (-1, -1), 5),
            ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ]))
        story.append(sig_table)
        
        # Footer
        story.append(Spacer(1, 5*mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=HexColor("#c5cfe0")))
        
        footer_style = ParagraphStyle(
            'footer', parent=styles['Normal'],
            fontSize=7, textColor=mid_gray,
            alignment=TA_CENTER
        )
        story.append(Paragraph(
            f"Generated by CitizenAI • Agentic Government Form Assistant • {date_str} • This is a computer-generated document",
            footer_style
        ))
        
        doc.build(story)
        buffer.seek(0)
        return buffer.read()
    
    def _generate_with_fpdf(self, form_config: dict, form_data: dict) -> bytes:
        """Fallback PDF generation using fpdf2."""
        from fpdf import FPDF
        
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_fill_color(26, 39, 68)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 15, form_config.get("form_name", "Certificate"), fill=True, ln=True, align="C")
        
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(5)
        
        for field in form_config.get("required_fields", []):
            fid = field["id"]
            value = form_data.get(fid, "—")
            if not value:
                value = "—"
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(60, 7, field["label"] + ":", ln=False)
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 7, str(value), ln=True)
        
        return pdf.output()
    
    def _generate_text_fallback(self, form_config: dict, form_data: dict) -> bytes:
        """Last resort: generate a text-based PDF placeholder."""
        content = f"=== {form_config.get('form_name', 'Certificate')} ===\n\n"
        content += f"Generated on: {datetime.now().strftime('%d %B %Y %H:%M')}\n\n"
        
        for field in form_config.get("required_fields", []):
            value = form_data.get(field["id"], "Not provided")
            content += f"{field['label']}: {value}\n"
        
        return content.encode()
    
    def _group_fields(self, form_config: dict, form_data: dict) -> dict:
        """Group form fields into logical sections."""
        personal_ids = {"name", "father_name", "mother_name", "dob", "gender"}
        contact_ids = {"address", "district", "state", "pin_code", "mobile_number"}
        id_ids = {"aadhaar_number", "pan_number", "voter_id_number"}
        
        sections = {
            "Personal Information": [],
            "Contact Information": [],
            "Government IDs": [],
            "Additional Details": []
        }
        
        for field in form_config.get("required_fields", []):
            fid = field["id"]
            if fid in personal_ids:
                sections["Personal Information"].append(field)
            elif fid in contact_ids:
                sections["Contact Information"].append(field)
            elif fid in id_ids:
                sections["Government IDs"].append(field)
            else:
                sections["Additional Details"].append(field)
        
        # Remove empty sections
        return {k: v for k, v in sections.items() if v}
