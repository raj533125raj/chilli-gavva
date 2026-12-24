"""Each guide names one free sheet or letter that fits it (job V2-F-3). Chosen by hand; a guide without a good match has none here."""
import re
from pathlib import Path

FITS = '''30-day-job-search-tracker-plan call-log to-do-list|52-week-savings-challenge-amounts net-worth-sheet|debt-payoff-7-step-plan-sheet loan-amortization-schedule net-worth-sheet
debt-snowball-vs-avalanche-tracker loan-amortization-schedule net-worth-sheet|does-your-resume-match-the-job-ad reference-letter|event-budget-spreadsheet-for-freelance-planners party-budget wedding-budget
family-budget-spreadsheet-for-beginners cash-flow-forecast net-worth-sheet|freelance-invoice-or-event-tracker invoice-template party-budget|freelance-invoice-tracker-spreadsheet-guide invoice-template payment-reminder-letter
freelancer-monthly-records-checklist expense-report mileage-log|freelancer-quarterly-records-checklist profit-and-loss expense-report|habit-ideas-that-fit-a-yes-or-no-box reading-log to-do-list
how-long-to-wait-for-a-reply-after-an-interview call-log thank-you-letter|how-long-will-it-take-to-pay-off-my-debt loan-amortization-schedule|how-many-hours-a-day-to-study-for-an-exam homework-tracker
how-much-to-save-each-month-for-yearly-bills cash-flow-forecast|how-to-break-a-school-project-into-weekly-steps project-tracker homework-tracker|how-to-build-a-sinking-fund-list-for-yearly-costs cash-flow-forecast
how-to-build-a-vendor-list-for-an-event client-list price-comparison|how-to-calculate-a-late-fee-on-an-invoice payment-reminder-letter invoice-template|how-to-do-a-monthly-category-check-with-a-simple-sheet expense-report petty-cash-log
how-to-fill-in-a-monthly-budget-worksheet cash-flow-forecast|how-to-find-forgotten-subscriptions rent-payment-tracker price-comparison|how-to-keep-a-semester-start-textbook-checklist price-comparison homework-tracker
how-to-list-every-debt-before-a-payment-plan net-worth-sheet loan-amortization-schedule|how-to-list-subscriptions-in-a-spreadsheet price-list|how-to-log-debt-payments-each-month loan-amortization-schedule
how-to-make-a-bill-calendar rent-payment-tracker cash-flow-forecast|how-to-make-a-chore-chart-for-the-family action-item-tracker plant-watering-schedule|how-to-make-a-visual-resume-that-is-easy-to-scan reference-letter
how-to-make-a-weekly-schedule-you-can-follow employee-schedule to-do-list|how-to-number-invoices invoice-template receipt-template|how-to-plan-2027-long-weekends travel-itinerary leave-tracker
how-to-plan-a-week-of-dinners-with-one-shopping-list grocery-list freezer-inventory|how-to-plan-home-maintenance-costs home-inventory maintenance-log|how-to-plan-pet-costs-for-the-new-year price-comparison
how-to-plan-spring-semester-book-costs-in-january price-comparison|how-to-plan-yearly-home-costs-in-january cash-flow-forecast electricity-bill-sheet|how-to-plan-your-january-job-search-in-four-weeks to-do-list call-log
how-to-read-a-remote-job-posting-before-you-apply price-comparison|how-to-review-your-debt-plan-after-the-first-quarter net-worth-sheet|how-to-set-a-freelance-hourly-rate break-even-analysis quotation-template
how-to-set-a-monthly-debt-check-date net-worth-sheet|how-to-set-milestones-for-a-long-assignment gantt-chart project-tracker|how-to-set-up-a-printable-planner-for-a-school-term class-list homework-tracker
how-to-show-a-gap-on-a-resume reference-letter|how-to-split-rent-with-roommates-by-income trip-expense-split rent-payment-tracker|how-to-start-a-habit-tracker-in-january reading-log
how-to-start-a-monthly-invoice-check-habit payment-reminder-letter invoice-template|how-to-start-a-weekly-money-check-habit-in-january petty-cash-log|how-to-start-a-weekly-planning-habit-for-a-new-term homework-tracker
how-to-start-the-year-with-a-spending-category-list expense-report|how-to-study-for-two-exams-in-one-week weighted-grade-calculator homework-tracker|how-to-track-client-costs-separately-from-personal-spending expense-report mileage-log
how-to-track-college-textbook-costs price-comparison|how-to-track-invoices-waiting-for-payment payment-reminder-letter cash-flow-forecast|how-to-track-job-applications-in-a-spreadsheet call-log
how-to-track-pet-expenses-in-a-spreadsheet expense-report|how-to-track-renewal-dates-for-subscriptions rent-payment-tracker|how-to-track-who-still-owes-you-after-an-event trip-expense-split payment-reminder-letter
how-to-write-a-cover-letter-that-matches-the-job reference-letter|how-to-write-a-follow-up-email-after-you-apply thank-you-letter call-log|how-to-write-a-one-page-debt-plan-in-january loan-amortization-schedule
how-to-write-a-payment-reminder-for-an-invoice payment-reminder-letter|how-to-write-a-resume-for-a-job-application reference-letter|how-to-write-a-short-professional-summary-line reference-letter
how-to-write-goals-for-2027-on-one-page action-item-tracker to-do-list|january-budget-reset-in-one-evening net-worth-sheet|monthly-subscription-review-routine price-comparison
new-year-money-check-in-with-one-spreadsheet net-worth-sheet|new-year-money-reset-checklist net-worth-sheet cash-flow-forecast|no-spend-month-rules-that-are-easy-to-keep grocery-list
planner-or-textbook-tracker homework-tracker|semester-planner-write-every-date-in-one-hour homework-tracker gpa-calculator|snowball-or-avalanche-how-to-choose-a-payment-order loan-amortization-schedule
study-plan-for-exams-in-four-weeks homework-tracker weighted-grade-calculator|subscription-tracker-or-cost-tracker price-comparison|thank-you-email-after-an-interview thank-you-letter
weekly-cleaning-schedule-one-small-job-a-day maintenance-log plant-watering-schedule|weekly-focus-planning-routine to-do-list|what-to-write-in-a-job-application-tracker call-log
which-2027-holidays-fall-on-a-weekend leave-tracker|which-job-resume-kit reference-letter resignation-letter|which-months-have-three-paychecks-in-2027 cash-flow-forecast overtime-calculator'''
FITS = {row.split()[0]: tuple(row.split()[1:]) for row in FITS.replace('\n', '|').split('|')}


def link_guides(site, base):
    """Adds the fitting free file to the end of each guide, as soon as that page is online. Returns how many guides got one."""
    import site_extras as sx
    import template_pages
    items, count = {i['slug']: i for i in template_pages.everything()}, 0
    for path in sorted((Path(site) / 'blog').glob('*/index.html')):
        wish = next((s for s in FITS.get(path.parent.name, ()) if (Path(site) / 'templates' / s / 'index.html').is_file()), None)
        if not wish:
            if path.parent.name == 'glossary' and (Path(site) / 'spreadsheet-help' / 'index.html').is_file():
                text = path.read_text(encoding='utf-8')
                url = base + '/spreadsheet-help/'
                if 'href="' + sx.e(url) + '"' not in text:
                    path.write_text(text.replace('</main>', f'<section class="more text"><p>How to do it in a sheet: <a href="{sx.e(url)}">short spreadsheet answers</a>.</p></section></main>', 1), encoding='utf-8')
                    count += 1
            continue
        text = path.read_text(encoding='utf-8')
        url = f'{base}/templates/{wish}/'
        if 'href="' + sx.e(url) + '"' in text:
            continue
        block = (f'<section class="more text"><h2>A free file for this</h2><p><a href="{sx.e(url)}">{sx.e(items[wish]["title"])}</a>: '
                 + sx.e(items[wish]['page']['line']) + '</p></section>')
        text = re.sub(r'</main>', lambda _m: block + '</main>', text, count=1)
        path.write_text(text, encoding='utf-8')
        count += 1
    import es_pages
    es_pages.pair_languages(site, base)
    which = Path(site) / 'which' / 'index.html'
    for shelf in ('templates', 'spreadsheet-help'):
        path = Path(site) / shelf / 'index.html'
        if which.is_file() and path.is_file():
            text, url = path.read_text(encoding='utf-8'), base + '/which/'
            if 'href="' + sx.e(url) + '"' not in text:
                path.write_text(text.replace('</main>', f'<section class="more text"><p>Not sure which one? <a href="{sx.e(url)}">Answer two or three short questions</a>.</p></section></main>', 1), encoding='utf-8')
    spanish, path, url = Path(site) / 'es' / 'index.html', Path(site) / 'templates' / 'index.html', base + '/es/'
    if spanish.is_file() and path.is_file() and 'href="' + sx.e(url) + '"' not in path.read_text(encoding='utf-8'):
        path.write_text(path.read_text(encoding='utf-8').replace('</main>', f'<section class="more text"><p lang="es"><a href="{sx.e(url)}" hreflang="es">Plantillas en español</a>, con todo traducido.</p></section></main>', 1), encoding='utf-8')
    return count
