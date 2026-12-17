from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def render_timetable(timetable):
    """Create a PDF from the same schedule data used by the web view."""
    output = BytesIO()
    page_size = landscape(A4)
    document = SimpleDocTemplate(
        output,
        pagesize=page_size,
        rightMargin=24,
        leftMargin=24,
        topMargin=28,
        bottomMargin=28,
        title='Weekly timetable'
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor('#172e50')
    teal = colors.HexColor('#087c8b')

    styles['Title'].textColor = navy

    cell_style = ParagraphStyle(
        'ScheduleCell',
        parent=styles['Normal'],
        fontSize=8,
        leading=11,
        textColor=navy
    )

    heading_style = ParagraphStyle(
        'ScheduleHeading',
        parent=cell_style,
        textColor=colors.white,
        fontName='Helvetica-Bold'
    )

    semester = timetable['semester']
    label = (
        f"{semester['semester_name']} {semester['year']}"
        if semester else 'No semester available'
    )

    story = [
        Paragraph('Academic Course &amp; Schedule Planner', styles['Title']),
        Paragraph('Weekly timetable — ' + escape(label), styles['Heading2']),
        Paragraph(
            f"{len(timetable['sections'])} registered sections | "
            f"{timetable['total_credits']} credits",
            styles['Normal']
        ),
        Spacer(1, 14)
    ]

    if not timetable['rows']:
        story.append(Paragraph('No active registered sections.', styles['Normal']))
    else:
        data = [[
            Paragraph(heading, heading_style)
            for heading in ['Start time'] + timetable['days']
        ]]

        for row in timetable['rows']:
            cells = [Paragraph(escape(row['start']), cell_style)]

            for day in timetable['days']:
                entries = []

                for section in row['days'][day]:
                    course = escape(section['course_code'])
                    name = escape(section['course_name'])
                    end = escape(section['end_time'])

                    entries.append(
                        f"<b>{course}</b><br/>{name}<br/>"
                        f"Section {section['section_number']}<br/>Ends {end}"
                    )

                cells.append(
                    Paragraph('<br/><br/>'.join(entries) or '—', cell_style)
                )

            data.append(cells)

        width = page_size[0] - 48
        table = Table(
            data,
            colWidths=[58] + [(width - 58) / 7] * 7,
            repeatRows=1,
            hAlign='LEFT'
        )

        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), teal),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.white, colors.HexColor('#edf6f8')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dce5ed')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 9)
        ]))

        story.append(table)

    document.build(story)
    output.seek(0)
    return output
