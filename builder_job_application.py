"""Stand-alone job application records with follow-up reminders and weekly counts."""
import money_sheets as ms

FORMAT = 'job_application'
DEFAULT_TITLE = 'Job Application Tracker'
KEYWORDS = ['job application tracker', 'stand-alone job application tracker', 'standalone job application tracker',
            'job applications spreadsheet', 'job search follow up tracker', 'application follow-up tracker',
            'interview notes tracker', 'application status tracker']
STATUSES = ['Applied', 'Interview', 'Offer', 'Rejected', 'No reply']
ROWS = 300


def design(spec=None):
    title = ms.normalize_title(spec, DEFAULT_TITLE)
    applications = ms.table_tab('Applications', [ms.col('Date applied', ms.DATE), ms.col('Company', width=24),
        ms.col('Role', width=24), ms.col('Job link', width=30), ms.col('Status', options=STATUSES),
        ms.col('Contact name', width=24), ms.col('Follow-up override', ms.DATE),
        ms.col('Follow-up due', formula=lambda r: f'=IF(AND(E{r}="Applied",ISNUMBER(J{r}),J{r}<=TODAY()),"Due","")'),
        ms.col('Notes', width=36),
        ms.col('Effective follow-up date', ms.DATE, 24,
               formula=lambda r: f'=IF(NOT(ISNUMBER(A{r})),"",IF(ISNUMBER(G{r}),G{r},A{r}+7))')], ROWS)
    applications['conditions'] = [(f'G2:J{ROWS + 1}', '$H2="Due"')]
    interviews = ms.table_tab('Interview Notes', [ms.col('Date', ms.DATE),
        ms.col('Company', width=24, validation=f'Applications!$B$2:$B${ROWS + 1}'), ms.col('Role', width=24),
        ms.col('Interview notes', width=42), ms.col('Next step', width=36)], 100)
    lists = ms.form_tab('Lists', [('Visible status list', 'title')] + [(s, 'text') for s in STATUSES])
    settings = ms.form_tab('Settings', [('Weekly review', 'title'), ('', 'blank'),
        ('Week ending in review (optional real date)', 'input', None, ms.DATE),
        ('Leave blank for the current week. Each chart week starts Monday.', 'text')])
    status_range = ms.rng(applications, 'Status')
    date_range = ms.rng(applications, 'Date applied')
    lines = [('Summary', 'title'), ('', 'blank'), ('Status', 'head', ['Count'])]
    for status in STATUSES:
        lines.append((status, 'row', [(ms.NUMBER, f'=COUNTIF({status_range},"{status}")')]))
    lines += [('Follow-ups due', 'row', [(ms.NUMBER, '=COUNTIF(' + ms.rng(applications, 'Follow-up due') + ',"Due")')]),
              ('Total applications', 'row', [(ms.NUMBER, f'=COUNT({date_range})')]),
              ('', 'blank'), ('Week starting Monday', 'head', ['Applications', 'Chart label'])]
    first = len(lines) + 1
    last = first + 11
    anchor = 'IF(ISNUMBER(Settings!$B$3),Settings!$B$3,TODAY())'
    monday = f'{anchor}-WEEKDAY({anchor},2)+1'
    for week in range(12):
        row = len(lines) + 1
        # The first column is a locked real date; a text copy labels the chart.
        lines.append(('Week', 'row', [(ms.NUMBER, f'=COUNTIFS({date_range},">="&A{row},{date_range},"<"&A{row}+7)'),
                                     (ms.TEXT, f'=TEXT(A{row},"yyyy-mm-dd")')], f'={monday}-{7 * (11 - week)}', ms.S_DATE))
    summary = ms.form_tab('Summary', lines, widths=(30, 22, 24))
    summary['chart'] = {'title': 'Applications each week', 'categories': f'Summary!$C${first}:$C${last}',
                        'values': f'Summary!$B${first}:$B${last}', 'row': last + 2}
    start = ms.start_here(title, ['Applications: enter real dates, company, role and stage. Lists stays visible and explains the stage values.',
        'Effective follow-up date defaults to seven days after applying. Type a different date in Follow-up override to change it.',
        'Due turns red only for Applied records when the effective date is today or earlier.',
        'Interview Notes records your own notes. Summary shows stage counts, due count and a twelve-week chart.',
        'This records applications only. It sends no messages and does not promise interviews or work.'])
    instructions = ms.form_tab('Instructions', [('Application record instructions', 'title'),
        ('Type dates as real spreadsheet dates; display format is yyyy-mm-dd. Text dates do not trigger reminders.', 'text'),
        ('Leave the override blank to use the calculated seven-day date shown in Effective follow-up date.', 'text'),
        ('Update the status yourself. The visible Lists tab shows all dropdown values.', 'text'),
        ('Export your own records using Save As CSV. This sheet never contacts employers.', 'text')])
    return {'format': FORMAT, 'title': title, 'accent': '#455C76', 'band': 'JOB APPLICATION RECORDS',
            'tagline': 'Applications, stages, follow-up dates and interview notes in one workbook',
            'tabs': [start, instructions, applications, summary, lists, interviews, settings],
            'previews': [{'tab': 'Applications', 'caption': 'Applications and follow-up reminders'},
                         {'tab': 'Summary', 'caption': 'Stage counts and weekly applications'},
                         {'tab': 'Interview Notes', 'caption': 'Your interview notes and next steps'}],
            'features': ['Application stage dropdowns and real dates', 'Editable follow-up override and calculated default date',
                         'Red due reminders for Applied records only', 'Interview notes and a twelve-week count chart'], 'printable': True}


def build(spec, out_dir):
    return ms.build(design(spec), out_dir, spec=spec)
