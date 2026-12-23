"""True family monthly budget: income, bills, spending, funds, goals and annual review."""
from pathlib import Path
import money_sheets as ms

FORMAT = 'family_budget'
DEFAULT_TITLE = 'Family Monthly Budget Spreadsheet'
KEYWORDS = ['family monthly budget spreadsheet', 'true monthly family budget spreadsheet', 'family budget spreadsheet',
            'monthly family budget', 'family monthly budget', 'household monthly budget', 'household budget spreadsheet',
            'family spending plan', 'family income and bills', 'true family budget']
ROWS = 300
CATEGORIES = ['Home', 'Utilities', 'Food', 'Transport', 'Education', 'Care', 'Insurance', 'Other']


def design(spec=None):
    title = ms.normalize_title(spec, DEFAULT_TITLE)
    settings = ms.form_tab('Settings', [('Settings', 'title'), ('', 'blank'), ('Year', 'input'),
                                      ('Type the calendar year you want to review. Use one currency throughout.', 'text')])
    income = ms.table_tab('Income', [ms.col('Date', ms.DATE), ms.col('Source'), ms.col('Amount', ms.MONEY)], ROWS)
    def spending(name):
        return ms.table_tab(name, [ms.col('Date', ms.DATE), ms.col('Category', options=CATEGORIES),
                                  ms.col('Description', width=28), ms.col('Budget', ms.MONEY), ms.col('Actual', ms.MONEY),
                                  ms.col('Over budget', ms.MONEY, formula=lambda r: f'=IF(AND(D{r}="",E{r}=""),"",N(E{r})-N(D{r}))')], ROWS)
    bills, variable = spending('Fixed Bills'), spending('Variable Spending')
    moves = ms.table_tab('Savings Log', [ms.col('Date', ms.DATE), ms.col('Type', options=['Sinking fund', 'Savings goal']),
                                        ms.col('Name', width=28), ms.col('Amount', ms.MONEY), ms.col('Note', width=28)], ROWS)
    def goals(name, kind):
        amount, names, types = ms.rng(moves, 'Amount'), ms.rng(moves, 'Name'), ms.rng(moves, 'Type')
        return ms.table_tab(name, [ms.col('Name', width=28), ms.col('Target', ms.MONEY), ms.col('Target Date', ms.DATE),
                                  ms.col('Saved', ms.MONEY, formula=lambda r: f'=IF(A{r}="","",SUMIFS({amount},{names},A{r},{types},"{kind}"))'),
                                  ms.col('Remaining', ms.MONEY, formula=lambda r: f'=IF(A{r}="","",MAX(0,N(B{r})-N(D{r})))'),
                                  ms.col('Progress %', ms.NUMBER, formula=lambda r: f'=IF(N(B{r})<=0,"",MIN(100,MAX(0,N(D{r})/B{r}*100)))')], 200)
    sinking, saving = goals('Sinking Funds', 'Sinking fund'), goals('Savings Goals', 'Savings goal')
    annual = [('Annual Overview', 'title'), ('', 'blank'),
              ('Month', 'head', ['Income', 'Bills planned', 'Bills actual', 'Spending planned', 'Spending actual', 'Saved', 'Left'])]
    year = 'Settings!$B$3'
    def month_total(tab, name, month):
        return f'=IF(N({year})<=0,"",' + ms.sum_in_month(ms.rng(tab, name), ms.rng(tab, 'Date'), year, month) + ')'
    for month, name in enumerate(ms.MONTHS, 1):
        row = len(annual) + 1
        annual.append((name, 'row', [(ms.MONEY, month_total(income, 'Amount', month)),
                                    (ms.MONEY, month_total(bills, 'Budget', month)),
                                    (ms.MONEY, month_total(bills, 'Actual', month)),
                                    (ms.MONEY, month_total(variable, 'Budget', month)),
                                    (ms.MONEY, month_total(variable, 'Actual', month)),
                                    (ms.MONEY, month_total(moves, 'Amount', month)),
                                    (ms.MONEY, f'=IF(N({year})<=0,"",N(B{row})-N(D{row})-N(F{row})-N(G{row}))')]))
    annual.append(('Year total', 'row', [(ms.MONEY, f'=SUM({letter}4:{letter}15)') for letter in 'BCDEFGH']))
    summary = ms.form_tab('Summary', [('Summary', 'title'), ('', 'blank'), ('All records', 'head', ['Total']),
        ('Income recorded', 'row', [(ms.MONEY, '=SUM(' + ms.rng(income, 'Amount') + ')')]),
        ('Fixed bills actual', 'row', [(ms.MONEY, '=SUM(' + ms.rng(bills, 'Actual') + ')')]),
        ('Variable spending actual', 'row', [(ms.MONEY, '=SUM(' + ms.rng(variable, 'Actual') + ')')]),
        ('Savings contributions', 'row', [(ms.MONEY, '=SUM(' + ms.rng(moves, 'Amount') + ')')]),
        ('Left after recorded outgoings', 'row', [(ms.MONEY, '=B4-B5-B6-B7')])])
    start = ms.start_here(title, ['Settings: type your year. Income: record income dates and amounts.',
        'Fixed Bills and Variable Spending: enter planned and actual spending; red cells show overspending.',
        'Sinking Funds and Savings Goals: enter targets. Savings Log: record each contribution using the exact name and type.',
        'Annual Overview compares all twelve months. Dashboard filters income by month. This is record-keeping only.'])
    result = {'format': FORMAT, 'title': title, 'accent': '#315E68', 'band': 'FAMILY MONTHLY BUDGET',
              'tagline': 'A real household plan with annual totals, funds and savings goals',
              'tabs': [start, settings, income, bills, variable, sinking, saving, moves,
                       ms.form_tab('Annual Overview', annual, widths=(20, 16, 16, 16, 18, 18, 16, 16)), summary],
              'previews': [{'tab': 'Fixed Bills', 'caption': 'Plan versus actual bills'},
                           {'tab': 'Annual Overview', 'caption': 'Twelve-month household overview'},
                           {'tab': 'Savings Goals', 'caption': 'Goals linked to actual contributions'}],
              'features': ['Monthly income, fixed bills and variable spending', 'Planned versus actual totals and red overspending cells',
                           'Sinking funds and savings goals linked to the Savings Log', 'Twelve-month annual overview and dashboard'],
              'printable': True}
    return result


def build(spec, out_dir):
    return ms.build(design(spec), out_dir, spec=spec)
