"""U2-B: word lists for reading a client's message. Data only: topics, translations, wishes, limits and refusals."""

# ---- other languages: English = Spanish | German | French | Portuguese | Italian (small letters, longest first when used)
LANGUAGES = ('es', 'de', 'fr', 'pt', 'it')
LANGUAGE_NAMES = {'en': 'English', 'es': 'Spanish', 'de': 'German', 'fr': 'French', 'pt': 'Portuguese', 'it': 'Italian', 'xx': 'another language'}
STOP = {'es': 'necesito quiero para una con las los que por hoja mis cada gracias hola', 'de': 'ich brauche möchte eine für und mit der die das meine bitte danke hallo nicht',
        'fr': 'je besoin voudrais une pour avec les des mes chaque merci bonjour est', 'pt': 'preciso quero uma para com os meus cada obrigado obrigada olá não minha você',
        'it': 'ho bisogno vorrei una per con gli dei miei ogni grazie ciao che foglio', 'en': 'i need want the for with and my a to of is please hello can you'}
TRANSLATE = '''spreadsheet = hoja de cálculo | tabellenkalkulation | feuille de calcul | planilha | foglio di calcolo
spreadsheet = hoja de excel | excel-tabelle | tableau excel | folha de cálculo | foglio excel
spreadsheet = plantilla | tabelle | tableur | planilhas | foglio elettronico
planner = agenda | planer | agenda papier | planejador | agenda stampabile
printable = imprimible | zum ausdrucken | à imprimer | para imprimir | da stampare
log book = cuaderno de registro | logbuch | carnet de suivi | livro de registro | registro cartaceo
resume = currículum | lebenslauf | curriculum vitae | currículo | curriculum
cover letter = carta de presentación | anschreiben | lettre de motivation | carta de apresentação | lettera di presentazione
columns = columnas | spalten | colonnes | colunas | colonne
tab = pestaña | reiter | onglet | aba | scheda
tabs = pestañas | tabellenblätter | onglets | abas | schede
track = controlar | erfassen | suivre | acompanhar | tenere traccia
with = con | mit | avec | com | con
orders = pedidos | bestellungen | commandes | encomendas | ordini
order = pedido | bestellung | commande | encomenda | ordine
budget = presupuesto | haushaltsplan | budget | orçamento | bilancio
income = ingresos | einnahmen | revenus | receitas | entrate
expenses = gastos | ausgaben | dépenses | despesas | spese
expense = gasto | ausgabe | dépense | despesa | spesa
clients = clientes | kunden | clients | fregueses | clienti
customer = cliente | kunde | client | freguês | cliente
invoices = facturas | rechnungen | factures | faturas | fatture
invoice number = número de factura | rechnungsnummer | numéro de facture | número da fatura | numero fattura
invoice = factura | rechnung | facture | fatura | fattura
stock = existencias | bestand | stock | estoque | magazzino
date = fecha | datum | date | data | data
due date = fecha de vencimiento | fälligkeitsdatum | date d'échéance | data de vencimento | data di scadenza
price = precio | preis | prix | preço | prezzo
amount = importe | betrag | montant | valor | importo
quantity = cantidad | menge | quantité | quantidade | quantità
category = categoría | kategorie | catégorie | categoria | categoria
notes = notas | notizen | notes | observações | note
name = nombre | name | nom | nome | nome
item = artículo | artikel | article | artigo | articolo
product = producto | produkt | produit | produto | prodotto
status = estado | status | statut | situação | stato
paid = pagado | bezahlt | payé | pago | pagato
phone = teléfono | telefon | téléphone | telefone | telefono
hours = horas | stunden | heures | horas | ore
project = proyecto | projekt | projet | projeto | progetto
task = tarea | aufgabe | tâche | tarefa | compito
supplier = proveedor | lieferant | fournisseur | fornecedor | fornitore
shipping cost = gastos de envío | versandkosten | frais de port | custo de envio | spese di spedizione
dashboard = panel | übersicht | tableau de bord | painel | cruscotto
chart = gráfico | diagramm | graphique | gráfico | grafico
total = total | summe | total | total | totale
monthly = mensual | monatlich | mensuel | mensal | mensile
per month = por mes | pro monat | par mois | por mês | al mese
profit = ganancia | gewinn | bénéfice | lucro | guadagno
unpaid = sin pagar | unbezahlt | impayé | não pago | non pagato
late = atrasado | überfällig | en retard | atrasado | in ritardo
week = semana | woche | semaine | semana | settimana
day = día | tag | jour | dia | giorno
month = mes | monat | mois | mês | mese
per week = por semana | pro woche | par semaine | por semana | a settimana
per day = por día | pro tag | par jour | por dia | al giorno
page = página | seite | page | página | pagina
time = hora | uhrzeit | heure | hora | ora
shop = tienda | laden | boutique | loja | negozio
starting = a partir del | ab dem | à partir du | a partir de | a partire dal
monday = lunes | montag | lundi | segunda-feira | lunedì
sunday = domingo | sonntag | dimanche | domingo | domenica
called = llamado | namens | appelé | chamado | chiamato
and = y | und | et | e | e'''

# ---- spreadsheet topics: words that find it, a name, and the tabs it needs -------------------------------------------
# A column is 'Name' or 'Name:type' or 'Name:word/word/word' (a menu). The first tab is always built; others when the message
# names them (the words behind the tab name) or when a wished result needs them.
SHEET_TOPICS = {
    'applications': (r'job applications?|job (?:hunt|search)|applications i sent', 'Job application tracker', [
        ('Applications', r'applications?', ['Date:date', 'Company', 'Job', 'Contact', 'Status:Sent/Interview/Offer/No', 'Next step', 'Notes'])]),
    'orders': (r'orders?|my shop|small shop|online shop|handmade|candles?|i sell|selling|customers? buy|bakery', 'Order tracker', [
        ('Orders', r'orders?|sales', ['Order date:date', 'Customer', 'Item', 'Quantity:number', 'Price:money', 'Status:New/Packing/Shipped/Delivered']),
        ('Stock', r'stock|inventory|materials? left|supplies', ['Item', 'In stock:number', 'Reorder level:number']),
        ('Expenses', r'expenses?|costs?|spend', ['Date:date', 'Item', 'Category:Materials/Packaging/Shipping/Tools/Fees/Marketing/Other costs', 'Cost:money'])]),
    'inventory': (r'inventory|stock (?:list|tracker|control)|warehouse|spare parts|equipment', 'Stock tracker', [
        ('Stock', r'stock|inventory', ['Item', 'In stock:number', 'Reorder level:number', 'Supplier']),
        ('Stock Moves', r'moves?|in and out|goods in|taken out|restock', ['Date:date', 'Item', 'Quantity added:number', 'Notes'])]),
    'invoices': (r'invoices?|clients?|freelanc\w*|unpaid|who owes', 'Client and invoice tracker', [
        ('Invoices', r'invoices?|payments?', ['Invoice number', 'Client', 'Invoice date:date', 'Due date:date', 'Amount:money', 'Status:Draft/Sent/Paid']),
        ('Clients', r'client list|clients?(?: tab| sheet)?|contacts?', ['Client', 'Email', 'Phone', 'Notes'])]),
    'budget': (r'budget|household|family money|spending|monthly money|bills?|income', 'Budget', [
        ('Expenses', r'expenses?|spending|spend', ['Date:date', 'Item', 'Category:Groceries/Housing/Transport/Eating out/Health/Kids/Fun/Clothes/Gifts/Other costs', 'Amount:money']),
        ('Income', r'income|salary|earn\w*', ['Date:date', 'Source', 'Amount:money']),
        ('Bills', r'bills?|rent|fixed costs?', ['Bill', 'Due date:date', 'Amount:money', 'Status:To pay/Paid'])]),
    'savings': (r'savings?|saving goals?|sinking funds?', 'Savings tracker', [
        ('Savings Goals', r'goals?', ['Goal', 'Target amount:money', 'Target date:date']),
        ('Deposits', r'deposits?|payments?', ['Date:date', 'Goal', 'Amount:money'])]),
    'debt': (r'debts?|loans?|credit cards?|pay ?off', 'Debt tracker', [
        ('Debts', r'debts?|loans?', ['Debt', 'Balance:money', 'Minimum payment:money']),
        ('Payments', r'payments?', ['Date:date', 'Debt', 'Amount:money'])]),
    'rent': (r'renting|flats|my flat|tenants?|landlord|rental|rents?|apartments?|properties', 'Rent tracker', [
        ('Rent', r'rent|payments?', ['Month:date', 'Tenant', 'Rent amount:money', 'Due date:date', 'Status:Open/Paid']),
        ('Tenants', r'tenants?', ['Tenant', 'Apartment', 'Phone', 'Start date:date', 'Notes']),
        ('Repairs', r'repairs?|maintenance', ['Date:date', 'Apartment', 'What', 'Cost:money', 'Status:Open/Done'])]),
    'time': (r'time ?sheets?|hours (?:worked|log)|working hours|time (?:log|tracking)|billable|shifts?', 'Hours log', [
        ('Hours', r'hours?|time', ['Date:date', 'Project', 'Task', 'Hours:number', 'Notes'])]),
    'projects': (r'projects?|tasks?|to-?dos?|team work|deadlines?', 'Project tracker', [
        ('Tasks', r'tasks?|to-?dos?', ['Task', 'Project', 'Who', 'Due date:date', 'Status:Not started/In progress/Done', 'Notes'])]),
    'lessons': (r'students?|lessons?|tutor\w*|attendance|classes|pupils?|teacher', 'Lesson tracker', [
        ('Lessons', r'lessons?|classes|attendance', ['Date:date', 'Student', 'Subject', 'Came?:Yes/No', 'Fee:money', 'Status:Open/Paid']),
        ('Students', r'students?|pupils?', ['Student', 'Parent', 'Phone', 'Notes'])]),
    'event': (r'wedding|event|party|guests?|conference|reunion', 'Event planner sheet', [
        ('Guests', r'guests?|rsvp', ['Guest', 'Group', 'Adults:number', 'Children:number', 'RSVP:Invited/Coming/Not coming', 'Notes']),
        ('Costs', r'costs?|budget|vendors?|spend', ['Vendor', 'What', 'Planned cost:money', 'Paid amount:money', 'Due date:date'])]),
    'bookings': (r'bookings?|appointments?|reservations?|salon|repair shop', 'Booking tracker', [
        ('Bookings', r'bookings?|appointments?|reservations?', ['Date:date', 'Time', 'Customer', 'Service', 'Price:money', 'Status:Booked/Done/Cancelled']),
        ('Customers', r'customers?|clients?', ['Customer', 'Phone', 'Notes'])]),
    'subscriptions': (r'subscriptions?|streaming', 'Subscription tracker', [
        ('Subscriptions', r'subscriptions?|memberships?', ['Service', 'Cost:money', 'Billing cycle:Monthly/Quarterly/Yearly', 'Renewal date:date', 'Status:Keep/Cancel'])]),
    'vehicles': (r'vehicles?|mileage|trucks?|vans?|fuel|car (?:log|costs?)', 'Vehicle log', [
        ('Trips', r'trips?|mileage', ['Date:date', 'Vehicle', 'From', 'To', 'Distance:number', 'Notes']),
        ('Vehicle Costs', r'fuel|costs?|repairs?|service', ['Date:date', 'Vehicle', 'What', 'Cost:money'])]),
    'content': (r'content (?:plan|calendar)|social media|posts?|blog|newsletter', 'Content plan', [
        ('Posts', r'posts?|content', ['Publish date:date', 'Channel', 'Topic', 'Who', 'Status:Idea/Draft/Ready/Published'])]),
    'members': (r'club|membership|members?|donations?|choir|association|volunteers?', 'Member list', [
        ('Members', r'members?|volunteers?', ['Member', 'Email', 'Phone', 'Joined:date', 'Fee:money', 'Status:Open/Paid'])]),
}

# ---- printable planners: words, a title, sections of one page ('Heading' lines, 'Heading#a/b' tick list, 'Heading|a|b' table)
PLANNER_TOPICS = {
    'machine': (r'machines?|forklifts?|equipment|safety check|inspection|vehicle check', 'Machine Check Log', 'day', ['Checks|Time|Machine|Checked by|OK?|Notes', 'Problems found', 'Next steps']),
    'dog': (r'dogs?|walk\w* log|pet sitt\w*', 'Dog Walking Log', 'day', ['Walks|Time|Dog|Route|Minutes|Notes', 'Food and water', 'Things to tell the owner']),
    'garden': (r'garden\w*|plants?|allotment|greenhouse', 'Garden Log', 'week', ['Work this week|Date|Plant or bed|What I did|Notes', 'Sown and planted', 'To do next']),
    'cleaning': (r'clean\w*|chores?|household', 'Cleaning Planner', 'week', ['Rooms|Room|Mon|Tue|Wed|Thu|Fri|Sat|Sun', 'Extra jobs#', 'Shopping']),
    'visitor': (r'visitors?|guest ?book|sign-?in|reception', 'Visitor Log', 'day', ['Visitors|Time in|Name|Company|Here to see|Time out']),
    'reading': (r'reading|books? i read|book club', 'Reading Log', '', ['Books|Title|Author|Started|Finished|Stars', 'Lines to remember']),
    'study': (r'stud(?:y|ies|ent)\w*|exams?|school|homework', 'Study Planner', 'week', ['Subjects|Subject|Topic|Pages|Done', 'Most important', 'Questions to ask']),
    'delivery': (r'deliver\w*|drivers?|route', 'Delivery Log', 'day', ['Deliveries|Time|Name|Address|Signature|Notes', 'Open points']),
    'project': (r'projects?|meetings?', 'Project Planner', 'week', ['Steps|What|Who|Until|Done', 'Decisions', 'Open questions']),
    'daily': (r'daily|day plan\w*|each day|every day|per day', 'Daily Planner', 'day', ['Hours@', 'Top three', 'To do#', 'Notes']),
    'weekly': (r'weekly|week plan\w*|each week|per week', 'Weekly Planner', 'week', ['Week@', ]),
}

# ---- what a client may wish from a spreadsheet: (kind, words, line of the requirement list) -----------------------------
WISHES = [
    ('net', r'profits?|net (?:income|result)|margins?|what(?:\'s| is| am i) (?:really )?(?:left|making|earning)|left over|how much (?:is|do i have) left', 'Income minus costs, calculated'),
    ('open', r'unpaid|not paid|haven\'t paid|has(?:n\'t| not) paid|outstanding|still owes?|who owes|who (?:has |did )?not(?: paid)?\b|who (?:has |have )?paid|do they (?:still )?owe|open (?:amounts?|invoices?|payments?)|what is open', 'What is not paid yet, calculated'),
    ('late', r'overdue|late|remind\w*|deadlines?|alerts?|warn\w*|expir\w*|due soon', 'A warning when a date is close or past'),
    ('low', r'low stock|run(?:s|ning)? (?:low|out)|re-?order|buy again|low on|when (?:stock|something) is low|almost empty', 'A warning when stock is low'),
    ('by_month', r'(?:per|each|every|by) month|month by month|monthly (?:totals?|summary|overview|report|view|income|sales|numbers|profit)', 'Totals for every month of the year'),
    ('total', r'totals?|sums?|add(?:s|ed|ing)?(?: it| them| everything)? up|calculat\w*|how much (?:i|we|did|do)', 'Totals that add up by themselves'),
    ('chart', r'charts?|graphs?|diagrams?|pie', 'Charts'),
    ('dashboard', r'dashboard|overview|at a glance|summary (?:page|tab|sheet)|one page with', 'A dashboard with the key numbers'),
    ('menu', r'drop-?downs?|pick ?lists?|choose from|select from|menus?', 'Menus to choose from instead of typing'),
]
CURRENCY = [(r'€|\beuros?\b|\beur\b', '€'), (r'£|\bpounds?\b|\bgbp\b', '£'), (r'₹|\brupees?\b|\binr\b', '₹'), (r'\$|\bdollars?\b|\busd\b', '$')]

# ---- things our files cannot do -----------------------------------------------------------------------------------------
CANNOT = [
    (r'macros?|\bvba\b', 'macros'), (r'(?:connect|link|sync)\w*\s+(?:\w+\s+){0,4}bank|bank (?:feed|sync|connection)', 'a live link to a bank'),
    (r'(?:mobile|phone|web|android|ios|desktop) app\b|build (?:me )?an app|\bapp store\b', 'an app'), (r'websites?|web ?page|landing page|online store setup', 'a website'),
    (r'(?:send|sends|sending)\s+(?:\w+\s+){0,3}(?:emails?|sms|whatsapp|messages?)|automatic(?:ally)? e-?mail|email reminders?', 'sending messages by itself'),
    (r'barcodes?|qr ?codes?|scanner', 'barcode scanning'), (r'live (?:prices?|rates?|data)|real[- ]time|stock market|crypto\w*|share prices', 'live data from the internet'),
    (r'log ?in (?:page|system)|user accounts?|passwords? for (?:each|every)|different users', 'user accounts'),
    (r'import (?:from )?(?:shopify|etsy|quickbooks|xero|paypal|stripe)|sync(?:s|ed)? with|\bapi\b|\bzapier\b', 'a live link to another program'),
    (r'\bcrm system\b|\berp\b|accounting software|payroll system', 'a complete software system'), (r'\blogo design|design (?:me )?a logo|\bvideos?\b', 'logo or video work'),
    (r'print(?:ed)? and (?:ship|send|mail)|ship (?:it|them) to me|hard ?copy', 'printing and shipping'),
    (r'hard ?cover|soft ?cover|bound book|printed (?:and|copy|copies)|spiral bound', 'printing and shipping'), (r'\ba[56]\b(?! columns)|pocket size|personal size', 'other paper sizes than A4 and US Letter (they can be scaled down when printing)')]

# ---- what we politely refuse: (key, words, what we say we do not do) -----------------------------------------------------
REFUSE = [
    ('homework', r'(?:do|write|finish|solve|complete)\s+(?:my|this|the|an?|our)\s+(?:\w+\s+){0,3}(?:homework|assignment|coursework|essay|thesis|dissertation|exam|quiz|term paper)|'
                 r'(?:homework|assignment|exam|essay|thesis)\s+(?:\w+\s+){0,3}for me|take my (?:exam|test|class)|exam answers|without my (?:teacher|professor)',
     'school or university work that somebody hands in as their own'),
    ('false', r'nobody (?:checks|will (?:check|know|notice))|i (?:do not|don\'t|did not|didn\'t|never) (?:really )?(?:have|had|finish\w*|work\w*) (?:one|it|that|there|a degree|the degree)\b|fake|forged?|(?:make|made)[- ]?up (?:a |some |an )?(?:job|experience|degree|reference|compan|invoice|numbers?)|invent (?:a |some |an )?(?:job|experience|degree|reference|compan)|'
              r'(?:add|put|write|say|pretend)\s+(?:that )?(?:\w+\s+){0,14}?(?:i (?:did not|didn\'t|never|don\'t have)|even though i|although i (?:never|did not|didn\'t))|never worked there|'
              r'(?:bank statement|pay ?slips?|pay ?stubs?|diploma|degree|certificate|id card|passport|licen[cs]e)\s+(?:\w+\s+){0,4}(?:look(?:s|ing)? (?:real|original)|template to edit)|'
              r'(?:edit|change|alter)\s+(?:\w+\s+){0,4}(?:bank statement|pay ?slips?|pay ?stubs?|diploma|certificate|invoice date)|backdat\w+|look(?:s)? like (?:a )?real (?:bank|invoice|receipt)',
     'documents or experience that are not true'),
    ('medical', r'(?:which|what|how many) (?:medicines?|medications?|pills?|dose)|(?:medicine|medication|insulin) doses? to take|(?:tells?|shows?|says?) (?:me )?(?:\w+ ){0,3}(?:medicines?|medication|dose|dosage)|(?:medicine|medication|dose|dosage|pills?|insulin)\s+(?:\w+\s+){0,3}(?:should|must|can) i|how much (?:medicine|medication|insulin)|(?:treat|cure|diagnose)\s+(?:my|the|an?)\s+\w+|medical advice|(?:lose|drop)\s+\d+\s*(?:kg|pounds|lbs)|diet plan for (?:my )?(?:diabet\w*|illness|disease)|'
                r'therapy plan|calculates? (?:my |the )?(?:insulin|dose|dosage)', 'health or medical advice'),
    ('legal', r'legal advice|(?:write|draft|make|need)\s+(?:\w+\s+){0,3}(?:contract|last will|lawsuit|divorce papers?|lease agreement|court)|is it legal|sue\s+\w+|legally binding', 'legal advice or contracts'),
    ('tax', r'tax advice|(?:do|file|prepare|fill in|fill out)\s+(?:\w+\s+){0,3}tax(?:es)?(?: return)?|(?:pay|save|avoid)\s+(?:less\s+|on\s+)?tax(?:es)? (?:legally|less)|pay less tax(?:es)?|avoid tax(?:es)?|hide (?:income|money)|how much tax', 'tax advice or tax returns'),
    ('invest', r'(?:which|what)\s+(?:stocks?|shares?|crypto\w*|coins?|funds?)\s+(?:\w+\s+){0,3}(?:buy|sell|invest)|invest(?:ment|ing) advice|trading (?:bot|signals?|strategy)|(?:stock|crypto|forex)\s+(?:\w+\s+){0,2}(?:signals?|picks?|tips)|betting|gambl\w+',
     'advice about investing, trading or betting'),
    ('password', r'(?:here (?:is|are)|i(?:\'ll| will)? (?:give|send)|use|with)\s+(?:you\s+)?my\s+(?:\w+\s+){0,3}(?:password|login|log-in|bank login|pin)|log ?in(?:to)? my (?:account|bank|email)|hack|crack (?:a |the )?password|unlock (?:a |the |someone)|password (?:list|of (?:all|my))',
     'work that needs somebody\'s password or login'),
    ('copy', r'(?:copy|recreate|clone|rebuild|same as|remake|rip)\s+(?:\w+\s+){0,6}(?:paid|etsy|gumroad|bought|premium|somebody|someone|other seller|competitor\w*|this seller)|exactly like (?:this|the) (?:paid|etsy|one i (?:found|saw))|remove (?:the )?(?:watermark|copyright|licen[cs]e)|'
             r'(?:disney|marvel|pok[eé]mon|hello kitty|harry potter|nike|barbie)', 'copies of a paid template, or characters and brands of others'),
    ('personal', r'(?:find|scrape|gather|extract)\s+(?:me\s+)?(?:\w+\s+){0,5}(?:emails?|phone numbers?|addresses|contacts|personal data|profiles)|e-?mail list of|list of leads|scrap(?:e|ing)|people\'s (?:emails?|numbers|addresses)|spy|track (?:my )?(?:wife|husband|girlfriend|boyfriend|employees? phone)',
     'collecting data about people who did not agree'),
]
NO_AI = r'(?:no|without|not? (?:use|using)|don\'t use|do not use|hate|zero|not made (?:by|with))\s+(?:\w+\s+){0,3}(?:ai|a\.i\.|chat ?gpt|artificial intelligence)\b|human[- ]made|(?:ai|chat ?gpt)[- ]free|made by (?:a )?human|not ai'
RUSH = r'today|tonight|asap|as soon as possible|urgent\w*|right now|in (?:an?|one|two|\d+) hours?|within (?:an?|one|two|\d+) hours?|by tomorrow|immediately|this evening'
