from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def gpa_label(value):
    return f'{value:.2f}' if value is not None else 'N/A'


def render_transcript(data):
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        title='Academic Transcript',
        leftMargin=32,
        rightMargin=32,
        topMargin=32,
        bottomMargin=38
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor('#172e50')
    teal = colors.HexColor('#087c8b')

    styles['Title'].textColor = navy
    styles['Heading2'].textColor = navy

    cell = ParagraphStyle(
        'TranscriptCell',
        parent=styles['Normal'],
        fontSize=9,
        leading=12,
        textColor=navy,
        splitLongWords=True
    )

    heading = ParagraphStyle(
        'TranscriptHeader',
        parent=cell,
        fontName='Helvetica-Bold',
        textColor=colors.white
    )

    student = data['student']
    story = [
        Paragraph('Academic Course &amp; Schedule Planner', styles['Title']),
        Paragraph('Academic Transcript', styles['Heading2']),
        Paragraph('Student: ' + escape(student['name']), styles['Normal']),
        Paragraph('Academic program: ' + escape(student['program_name']), styles['Normal']),
        Paragraph(
            'Current CGPA: ' + gpa_label(data['current_cgpa']) + ' / 4.00',
            styles['Normal']
        ),
        Spacer(1, 14)
    ]

    if not data['groups']:
        story.append(Paragraph('No course attempts recorded.', styles['Normal']))

    for group in data['groups']:
        term = f"{group['semester_name']} {group['year']}"
        story.append(Paragraph(escape(term), styles['Heading2']))
        story.append(Paragraph(
            'Semester GPA: ' + gpa_label(group['semester_gpa'])
            + ' | CGPA through semester: ' + gpa_label(group['cgpa_through_semester']),
            styles['Normal']
        ))
        story.append(Spacer(1, 7))

        labels = ['Code', 'Course', 'Credits', 'Grade', 'Points', 'Status']
        rows = [[Paragraph(label, heading) for label in labels]]

        for record in group['records']:
            points = gpa_label(record['points']) if record['points'] is not None else '—'
            values = [
                record['course_code'],
                record['course_name'],
                str(record['credit_hours']),
                record['grade_display'] or '—',
                points,
                record['status']
            ]

            rows.append([Paragraph(escape(value), cell) for value in values])

        table = Table(
            rows,
            colWidths=[70, 195, 48, 45, 45, 84],
            repeatRows=1,
            hAlign='LEFT'
        )
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), teal),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.white, colors.HexColor('#edf4f8')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dce5ed')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8)
        ]))
        story.append(table)
        story.append(Spacer(1, 12))

    story.append(Paragraph(
        'Repeated attempts remain in their original semesters. The current CGPA counts '
        'only the latest official grade per course. Active and dropped attempts have no grade points.',
        styles['Normal']
    ))

    def page_footer(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(navy)
        canvas.setFont('Helvetica', 8)
        canvas.drawString(32, 20, 'Academic Planner | Demonstration academic record')
        canvas.drawRightString(A4[0] - 32, 20, f'Page {doc.page}')
        canvas.restoreState()

    document.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    output.seek(0)
    return output
