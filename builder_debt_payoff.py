"""Debt snowball / avalanche payoff tracker (.xlsx + CSV): payoff order, months left, progress."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Union

import money_sheets as ms

FORMAT = "debt_payoff"
KEYWORDS = [
    "debt snowball tracker", "debt snowball spreadsheet", "debt avalanche tracker", "debt snowball", "debt avalanche", "debt payoff tracker", "debt payoff spreadsheet",
    "debt payoff planner", "debt tracker spreadsheet", "snowball method tracker", "avalanche method tracker",
    "pay off debt tracker", "debt free tracker", "credit card payoff tracker", "loan payoff tracker",
]
DEFAULT_TITLE = "Debt Snowball and Avalanche Payoff Tracker"
DEBTS, PAYMENTS = 20, 300
PROJECTION_MONTHS = 120


def normalize_spec(spec: Any) -> Dict[str, Any]:
    return {"title": ms.normalize_title(spec, DEFAULT_TITLE)}


def design(spec: Any = None) -> Dict[str, Any]:
    title = normalize_spec(spec)["title"]
    payments = ms.table_tab("Payments", [
        ms.col("Date", ms.DATE, 14), ms.col("Debt Name", ms.TEXT, 26, validation=f'Debts!$A$2:$A${DEBTS + 1}'), ms.col("Amount Paid", ms.MONEY, 16),
        ms.col("Note", ms.TEXT, 32)], PAYMENTS)
    pay_name, pay_amount = ms.rng(payments, "Debt Name"), ms.rng(payments, "Amount Paid")
    n = DEBTS + 1

    def paid(r):
        return f'=IF(A{r}="","",SUMIF({pay_name},A{r},{pay_amount}))'

    def left(r):
        return f'=IF(A{r}="","",MAX(0,N(B{r})-N(F{r})))'

    def progress(r):
        return f'=IF(OR(A{r}="",N(B{r})=0),"",ROUND(MIN(1,N(F{r})/B{r})*100,0))'

    def snowball(r):   # smallest balance left first; paid-off debts drop out; ties keep row order
        g = f"$G$2:$G${n}"
        return f'=IF(OR(A{r}="",N(G{r})<=0),"",COUNTIFS({g},">0",{g},"<"&G{r})+COUNTIFS($G$2:G{r},G{r}))'

    def avalanche(r):  # highest interest rate first (an empty rate counts as 0); ties keep row order
        g, c, upto_g, upto_c = f"$G$2:$G${n}", f"$C$2:$C${n}", f"$G$2:G{r}", f"$C$2:C{r}"
        return (f'=IF(OR(A{r}="",N(G{r})<=0),"",COUNTIFS({g},">0",{c},">"&N(C{r}))+IF(N(C{r})>0,COUNTIFS({upto_g},">0",{upto_c},N(C{r})),'
                f'COUNTIFS({upto_g},">0")-COUNTIFS({upto_g},">0",{upto_c},">0")))')

    def months(r):     # months left paying only the minimum (NPER), or a clear note
        return (f'=IF(OR(A{r}="",N(G{r})<=0),"",IF(N(D{r})<=0,"add a minimum payment",'
                f'IF(N(C{r})=0,ROUNDUP(G{r}/D{r},0),IFERROR(ROUNDUP(NPER(C{r}/1200,-D{r},G{r}),0),'
                f'"payment below interest"))))')

    debts = ms.table_tab("Debts", [
        ms.col("Debt Name", ms.TEXT, 26), ms.col("Starting Balance", ms.MONEY, 16),
        ms.col("Interest Rate % (APR)", ms.NUMBER, 14), ms.col("Minimum Payment", ms.MONEY, 16),
        ms.col("Due Day", ms.NUMBER, 10), ms.col("Paid So Far", ms.MONEY, 14, paid),
        ms.col("Balance Left", ms.MONEY, 14, left), ms.col("Progress %", ms.NUMBER, 11, progress),
        ms.col("Snowball Order", ms.NUMBER, 11, snowball), ms.col("Avalanche Order", ms.NUMBER, 11, avalanche),
        ms.col("Months Left (minimum only)", ms.NUMBER, 16, months)], DEBTS)

    # Payoff plan: order 1..20 for the chosen method; the extra payment goes to order 1.
    plan_lines = [("Payoff Plan", "title"), ("", "blank"),
                  ("Method (Snowball or Avalanche)", "input", ["Snowball", "Avalanche"]),
                  ("Extra payment each month (on top of minimums)", "input"), ("", "blank"),
                  ("Order", "head", ["Debt", "Balance Left", "Minimum Payment", "Pay This Month",
                                     "Months Left at This Payment"])]
    first = len(plan_lines) + 1
    for k in range(1, DEBTS + 1):
        r = first + k - 1
        match = (f'IF($B$3="Avalanche",MATCH({k},Debts!$J$2:$J${n},0),MATCH({k},Debts!$I$2:$I${n},0))')
        pick = lambda column: f'IFERROR(INDEX(Debts!${column}$2:${column}${n},{match}),"")'
        plan_lines.append((f"{k}", "row", [
            (ms.TEXT, f"={pick('A')}"), (ms.MONEY, f"={pick('G')}"), (ms.MONEY, f"={pick('D')}"),
            (ms.MONEY, f'=IF(B{r}="","",N(D{r})+IF({k}=1,N($B$4),0))'),
            (ms.NUMBER, f'=IF(OR(B{r}="",N(E{r})<=0),"",IFERROR(ROUNDUP(NPER(N(INDEX(Debts!$C$2:$C${n},{match}))'
                        f'/1200,-E{r},C{r}),0),"payment below interest"))')]))
    plan_lines += [("", "blank"),
                   ("When order 1 is paid off it drops out and the next debt moves up: add its old minimum "
                    "to your extra payment (the snowball).", "text")]
    plan = ms.form_tab("Payoff Plan", plan_lines, widths=(36, 28, 16, 16, 16, 24))

    bal, left_r = f"Debts!$B$2:$B${n}", f"Debts!$G$2:$G${n}"
    summary_lines = [("Summary", "title"), ("", "blank"), ("Totals", "head", ["Value"]),
                     ("Total starting debt", "row", [(ms.MONEY, f"=SUM({bal})")]),
                     ("Total paid so far", "row", [(ms.MONEY, f"=SUM({pay_amount})")]),
                     ("Total balance left", "row", [(ms.MONEY, f"=SUM({left_r})")]),
                     ("Progress % (paid / starting debt)", "row",
                      [(ms.NUMBER, f'=IF(SUM({bal})=0,"",ROUND(MIN(1,SUM(Debts!$F$2:$F${n})/SUM({bal}))*100,0))')]),
                     ("Progress bar", "row", [(ms.TEXT, ms.progress_bar("B7"))]),
                     ("Debts paid off", "row", [(ms.NUMBER, f'=COUNTIFS({bal},">0",{left_r},0)')]),
                     ("Debts still open", "row", [(ms.NUMBER, f'=COUNTIF({left_r},">0")')]),
                     ("Total minimum payments each month", "row",
                      [(ms.MONEY, f'=SUMIF({left_r},">0",Debts!$D$2:$D${n})')]),
                     ("Longest months left (minimum only)", "row",
                      [(ms.NUMBER, f'=IF(COUNT(Debts!$K$2:$K${n})=0,"",MAX(Debts!$K$2:$K${n}))')]),
                     ("Next debt to focus on (your method)", "row",
                      [(ms.TEXT, "='Payoff Plan'!B7")]),
                     ("", "blank"), ("Paid per month", "head", ["Paid"])]
    year = ms.YEAR_CELL
    for m, month in enumerate(ms.MONTHS, 1):
        summary_lines.append((month, "row", [(ms.MONEY, "=" + ms.sum_in_month(
            pay_amount, ms.rng(payments, "Date"), year, m))]))
    summary_lines.append(("The year comes from the yellow Year cell on the Dashboard tab.", "text"))
    summary = ms.form_tab("Summary", summary_lines, widths=(40, 26))

    start = ms.start_here(title, [
        "Debts tab: one row per debt with its name, starting balance, interest rate and minimum payment.",
        "Payments tab: every time you pay, add the date, the exact debt name and the amount.",
        "Payoff Plan tab: pick Snowball (smallest balance first) or Avalanche (highest rate first) and type "
        "any extra amount you can add each month.",
        "Summary tab: totals, progress % and a progress bar update by themselves.",
        "Pay the minimum on every debt and put the extra on order 1 until it is gone, then roll it to the next."])
    settings = ms.form_tab('Settings', [('Settings', 'title'), ('', 'blank'),
        ('Method (blank choice means Snowball)', 'row', [(ms.TEXT, '=IF(\'Payoff Plan\'!B3="Avalanche","Avalanche","Snowball")')]),
        ('Projection start date (type a real date)', 'input', None, ms.DATE),
        ('Extra payment (edit Payoff Plan B4)', 'row', [(ms.MONEY, "=N('Payoff Plan'!B4)")]),
        ('Estimates use your balances, APR and payments; rates and future payments may change.', 'text'),
        ('No finish date is promised. The projection stops after ten years; blank debts stay blank.', 'text')])
    instructions = ms.form_tab('Instructions', [('Debt record instructions', 'title'),
        ('Enter debts, record payments, and review Summary. Blank method means Snowball; choose Avalanche on Payoff Plan to change it.', 'text'),
        ('Payments accepts exact debt names. Both ordering methods break ties by the original row order.', 'text'),
        ('Balance Left records starting balance minus payments; it does not replace the lender statement.', 'text'),
        ('Comparison estimates monthly interest from your APR and rolls released minimums to the next ranked debt.', 'text'),
        ('Type a start date on Settings. Change Payoff Plan extra payment to compare what-if finish estimates.', 'text'),
        ('Estimate only. Based on the numbers you entered. Record-keeping only; not financial advice.', 'text')])
    projections = [_projection(method) for method in ('Snowball', 'Avalanche')]
    comparison = _comparison()
    result = {"format": FORMAT, "title": title, "accent": "#2f6f62", "band": "DEBT PAYOFF TRACKER · EXCEL + GOOGLE SHEETS",
            "tagline": "Snowball or avalanche order, months left and progress in one workbook",
            "tabs": [start, instructions, debts, payments, summary, settings, plan, comparison] + projections,
            "previews": [{"tab": "Debts", "caption": "Debts tab: payoff order, balance left and months left are formulas"},
                         {"tab": "Payoff Plan", "caption": "Payoff Plan: choose Snowball or Avalanche, the order updates"},
                         {"tab": "Summary", "caption": "Summary: totals, progress % and a progress bar"}],
            "features": ["Paid So Far and Balance Left per debt from your Payments tab (SUMIF)",
                         "Snowball order (smallest balance first) and Avalanche order (highest rate first)",
                         "Months left at the minimum payment (NPER), with a clear note if a payment is too low",
                         "Payoff Plan: the chosen method's order, this month's payment and months left",
                         "Summary: total debt, total paid, balance left, progress % and a progress bar",
                         "Side-by-side Snowball and Avalanche estimates from your own start date and extra-payment what-if"]}
    return result


def _projection(method):
    """Monthly amortization with capped minimums, ordered extra payments and rollover.

    Columns B:U closing balances, V:AO minimums, AP:BI allocated extra,
    BJ available extra after all minimums, BK:CD what is still owed after the minimum. Plain formulas only: a range
    inside N() or an array inside SUMPRODUCT is read differently by Excel, Google Sheets and Numbers. Helper sheet is inspectable via Unhide.
    """
    from product_builder import _col
    rank = 'I' if method == 'Snowball' else 'J'
    headings = [f'Debt {i + 1}' for i in range(DEBTS)]
    headings += [f'Minimum {i + 1}' for i in range(DEBTS)] + [f'Extra {i + 1}' for i in range(DEBTS)] + ['Extra available']
    headings += [f'Owed after minimum {i + 1}' for i in range(DEBTS)]
    lines = [('Month', 'head', headings)]
    lines.append(('Order', 'row', [(ms.NUMBER, f'=N(Debts!{rank}{i + 2})') for i in range(DEBTS)]))
    lines.append(('APR and starting minimums', 'row',
                  [(ms.NUMBER, f'=MAX(0,N(Debts!C{i + 2}))') for i in range(DEBTS)] +
                  [(ms.MONEY, f'=IF(N(Debts!G{i + 2})>0,MAX(0,N(Debts!D{i + 2})),0)') for i in range(DEBTS)]))
    lines.append(('Starting balance', 'row', [(ms.MONEY, f'=MAX(0,N(Debts!G{i + 2}))') for i in range(DEBTS)]))
    for month in range(1, PROJECTION_MONTHS + 1):
        row, previous = month + 4, month + 3
        closing, minimum, extra, owed = [], [], [], []
        for i in range(DEBTS):
            balance, low, additional = _col(i + 1), _col(i + 21), _col(i + 41)
            rest = _col(i + 62)
            need = f'N({balance}{previous})*(1+N({balance}$3)/1200)'
            minimum.append((ms.MONEY, f'=MIN(MAX(0,{need}),MAX(0,N({low}$3)))'))
            owed.append((ms.MONEY, f'=MAX(0,{need}-N({low}{row}))'))
            ahead = f'SUMIFS($BK{row}:$CD{row},$B$2:$U$2,"<"&{balance}$2,$B$2:$U$2,">0")'     # debts before this one
            extra.append((ms.MONEY, f'=IF(N({balance}$2)<=0,0,MIN({rest}{row},MAX(0,$BJ{row}-{ahead})))'))
            closing.append((ms.MONEY, f'=MAX(0,{need}-N({low}{row})-N({additional}{row}))'))
        available = (ms.MONEY, f'=MAX(0,SUM($V$3:$AO$3)+MAX(0,N(\'Payoff Plan\'!$B$4))-SUM(V{row}:AO{row}))')
        lines.append((str(month), 'row', closing + minimum + extra + [available] + owed))
    tab = ms.form_tab(method + ' Projection', lines, widths=[26] + [14] * 81)
    tab['hidden'] = True
    return tab


def _comparison():
    from product_builder import _col
    lines = [('Comparison', 'title'), ('Estimates only - not promised dates. Ten-year projection limit.', 'text'),
             ('Debt', 'head', ['Snowball finish estimate', 'Avalanche finish estimate', 'Minimum-only months', 'Progress'])]
    for i in range(DEBTS):
        debt_row, column = i + 2, _col(i + 1)
        dates = []
        for method in ('Snowball', 'Avalanche'):
            formula = (f'=IF(OR(Debts!A{debt_row}="",NOT(ISNUMBER(Settings!$B$4))),"",'
                       f'IFERROR(EDATE(Settings!$B$4,MATCH(0,\'{method} Projection\'!{column}4:{column}{PROJECTION_MONTHS + 4},0)-1),'
                       '"Beyond ten-year window"))')
            dates.append((ms.DATE, formula))
        lines.append((f'Debt row {debt_row}', 'row', dates +
                      [(ms.NUMBER, f'=Debts!K{debt_row}'), (ms.TEXT, ms.progress_bar(f'Debts!H{debt_row}'))],
                      f'=IF(Debts!A{debt_row}="","",Debts!A{debt_row})'))
    lines.append(('The hidden Projection tabs can be unhidden to inspect monthly balances, minimums and extra allocations.', 'text'))
    return ms.form_tab('Comparison', lines, widths=(30, 28, 28, 24, 30))


def build(spec: Dict[str, Any], out_dir: Union[str, Path]) -> List[str]:
    return ms.build(design(spec), out_dir, spec=spec)
