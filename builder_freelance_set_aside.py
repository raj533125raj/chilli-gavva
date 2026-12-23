"""Freelance income and set-aside records, with a buyer-entered percentage only."""
import money_sheets as ms

FORMAT = 'freelance_set_aside'
DEFAULT_TITLE = 'Freelance Income and Set-Aside Tracker'
KEYWORDS = ['freelance income and set aside tracker', 'freelance income and set-aside tracker',
            'freelancer income set aside', 'freelancer set-aside tracker', 'freelance quarterly income tracker',
            'quarterly income and expenses', 'income and set-aside tracker', 'quarterly set aside tracker']
CATEGORIES = ['Software', 'Equipment', 'Travel', 'Other']
ROWS = 300


def design(spec=None):
    title = ms.normalize_title(spec, DEFAULT_TITLE)
    def quarter(row):
        return f'=IF(ISNUMBER(A{row}),"Q"&ROUNDUP(MONTH(A{row})/3,0),"")'
    income = ms.table_tab('Income', [ms.col('Date received', ms.DATE), ms.col('Client', width=24),
        ms.col('Description', width=30), ms.col('Amount', ms.MONEY), ms.col('Quarter', formula=quarter),
        ms.col('Paid by', options=['Bank transfer', 'Card', 'Cash', 'Other'])], ROWS)
    expenses = ms.table_tab('Expenses', [ms.col('Date paid', ms.DATE), ms.col('Payee', width=24),
        ms.col('Category', options=CATEGORIES), ms.col('Amount', ms.MONEY), ms.col('Quarter', formula=quarter)], ROWS)
    settings = ms.form_tab('Settings', [('Settings', 'title'), ('', 'blank'),
        ('Set-aside percentage (your choice)', 'input'), ('Year', 'input'),
        ('No rate is supplied. Type your own percentage from zero to one hundred.', 'text'),
        ('Use one currency. This records your choice; it does not calculate tax or what you owe.', 'text')])
    settings['number_limits'] = [('B3', 0, 100), ('B4', 1900, 9999)]
    lines = [('Quarter Summary', 'title'), ('Export this clean table to CSV in your spreadsheet app for your own records.', 'text'),
             ('Quarter', 'head', ['Income total', 'Expense total', 'Net', 'Your set-aside'])]
    for quarter_index in range(1, 5):
        row = len(lines) + 1
        start = f'DATE(Settings!$B$4,{(quarter_index - 1) * 3 + 1},1)'
        totals = []
        for tab, date_name in ((income, 'Date received'), (expenses, 'Date paid')):
            amount, dates = ms.rng(tab, 'Amount'), ms.rng(tab, date_name)
            totals.append((ms.MONEY, f'=IF(OR(N(Settings!$B$4)<1900,N(Settings!$B$4)>9999),"",'
                           f'SUMIFS({amount},{dates},">="&{start},{dates},"<"&EDATE({start},3)))'))
        net = (ms.MONEY, f'=IF(B{row}="","",N(B{row})-N(C{row}))')
        aside = (ms.MONEY, f'=IF(OR(D{row}="",NOT(ISNUMBER(Settings!$B$3))),"",'
                           f'IF(OR(Settings!$B$3<0,Settings!$B$3>100),"Check your percentage",MAX(0,N(D{row}))*Settings!$B$3/100))')
        lines.append(('Q' + str(quarter_index), 'row', totals + [net, aside]))
    lines.append(('Total', 'row', [(ms.MONEY, f'=SUM({c}4:{c}7)') for c in 'BCDE']))
    summary = ms.form_tab('Summary', [('Summary', 'title'), ('', 'blank'), ('Chosen year', 'head', ['Total']),
        ('Income', 'row', [(ms.MONEY, "='Quarter Summary'!B8")]),
        ('Expenses', 'row', [(ms.MONEY, "='Quarter Summary'!C8")]),
        ('Net', 'row', [(ms.MONEY, "='Quarter Summary'!D8")]),
        ('Your set-aside', 'row', [(ms.MONEY, '=IF(NOT(ISNUMBER(Settings!B3)),"",IF(OR(Settings!B3<0,Settings!B3>100),"Check your percentage",\'Quarter Summary\'!E8))')]),
        ('Record-keeping only. No rate or tax advice is provided.', 'text')])
    start = ms.start_here(title, ['Settings: type your chosen year and your own set-aside percentage; no rate is filled in.',
        'Income and Expenses: record real payment dates and amounts. Expense categories are on Settings below.',
        'Quarter Summary: chosen-year totals and the amount you chose to set aside. Negative net produces zero set-aside.',
        'Export the Quarter Summary table using Save As CSV in Excel or Download CSV in Sheets. This does not calculate tax.'])
    instructions = ms.form_tab('Instructions', [('Income and set-aside records', 'title'),
        ('Enter income and expenses when received or paid. Choose your own percentage on Settings.', 'text'),
        ('Quarter Summary separates calendar years and clamps negative net to zero before applying your percentage.', 'text'),
        ('Leave the percentage empty if you have not chosen one. No rate, amount owed or tax treatment is supplied.', 'text'),
        ('This is a record only. It does not calculate tax and is not tax advice.', 'text')])
    settings['lines'] += [('', 'blank'), ('Expense categories', 'head')] + [(c, 'text') for c in CATEGORIES]
    return {'format': FORMAT, 'title': title, 'accent': '#365B72', 'band': 'FREELANCE INCOME AND SET-ASIDE RECORDS',
            'tagline': 'Quarterly income and expense records with your own chosen percentage',
            'tabs': [start, instructions, income, expenses, ms.form_tab('Quarter Summary', lines, widths=(24, 18, 18, 18, 24)), settings, summary],
            'previews': [{'tab': 'Income', 'caption': 'Record payments received'},
                         {'tab': 'Quarter Summary', 'caption': 'Calendar-year quarter totals'},
                         {'tab': 'Expenses', 'caption': 'Categorized expense records'}],
            'features': ['Income and expense logs with real dates and quarter formulas',
                         'Quarter totals for your chosen year', 'Blank buyer-entered set-aside percentage',
                         'Zero set-aside for negative net; clean summary for CSV export'], 'printable': True}


def build(spec, out_dir):
    return ms.build(design(spec), out_dir, spec=spec)
