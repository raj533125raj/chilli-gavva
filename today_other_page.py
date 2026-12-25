"""V5 endless list: what to do when a site shows something else: thirty cases, each with one thing to do. Used when he types what he sees.

find('verification code raledu')  -> the case or None.   Never a password, a code or money typed here; anything that asks money: stop."""
import re

STOP = 'Aa page close cheyandi, emi rayakandi.'
WAIT = 'Ippudu "Tarvata" nokkandi, repu chuddam.'
CASES = [                                                                  # (words he may type, title, one thing to do)
    (('code raledu', 'otp raledu', 'verification code raledu', 'sms raledu'), 'Code raaledu', '2 nimishalu aagi "Resend" okkasari nokkandi. Mail aithe Spam kuda chudandi.'),
    (('code tappu', 'invalid code', 'wrong code'), 'Code tappu antundi', 'Chivari ga vachina code ne rayandi; paatha code pani cheyadu.'),
    (('password marchipoya', 'password gurtu ledu', 'forgot password'), 'Password gurtu ledu', 'Aa site lo ne "Forgot password" nokkandi. Password ikkada eppudu pampakandi.'),
    (('account locked', 'account block', 'suspended', 'account aapesaru'), 'Account aapesaru', 'Kotha account cheyakandi. Site mail lo reason untundi; aa mail photo ikkada pampandi.'),
    (('captcha', 'robot kaadu', 'i am not a robot'), 'Robot kaadu ani adugutundi', 'Adi manishi ne cheyali: photos enchukoni Verify nokkandi.'),
    (('card adugutundi', 'credit card', 'card details'), 'Card details adugutundi', 'Mana panulaki card akkarledu. ' + STOP),
    (('dabbu adugutundi', 'pay now', 'upgrade adugutundi', 'subscription'), 'Dabbu kattamantundi', 'Free daari untundi: "Skip" leda "Maybe later" vethakandi. Lekapothe aapeyandi.'),
    (('free trial',), 'Free trial antundi', 'Trial tarvata dabbu theesukuntaru. Skip nokkandi.'),
    (('page not found', '404', 'page ledu'), 'Page ledu antundi', 'Address motham malli copy cheyandi, chivari akshram daaka.'),
    (('white page', 'khaali page', 'blank page', 'emi raavatledu'), 'Khaali page', 'Oka nimisham aagi page ni malli teravandi (refresh).'),
    (('english lo ledu', 'vere bhasha', 'language'), 'Vere bhasha lo undi', 'Page kinda chivarlo bhasha peru untundi, adi nokki English pettandi.'),
    (('button ledu', 'button kanipinchatledu'), 'Button kanipinchatledu', 'Kinda varaku scroll cheyandi. Phone lo lekapothe laptop lo chudandi.'),
    (('button nokkadam ledu', 'button grey', 'button pani cheyatledu'), 'Button nokkadam ledu', 'Star (*) unna khaali box edo migilindi; daanni nimpandi.'),
    (('laptop kavali', 'desktop only', 'use a computer'), 'Laptop kavali antundi', WAIT + ' Laptop daggara unnappudu 2 nimishala pani.'),
    (('app download', 'open in app', 'install app'), 'App pettamantundi', '"Continue in browser" nokkandi; app akkarledu.'),
    (('cookies', 'accept cookies'), 'Cookies adugutundi', '"Reject" leda "Only necessary" nokkandi. Pani aagadu.'),
    (('name taken', 'peru already undi', 'username taken'), 'Peru inkokaru vadutunnaru', 'Peru chivara "Shop" cherchandi, tarvata aa peru ikkada pampandi.'),
    (('email already', 'already registered', 'account already undi'), 'Account already undi', 'Manchide! Sign up badulu "Log in" nokkandi.'),
    (('photo pedda', 'file too large', 'size ekkuva'), 'Photo pedda ga undi', 'Aa photo ni ikkada pampandi; chinnadi chesi istanu.'),
    (('photo oppukoledu', 'invalid image', 'format'), 'Photo oppukoledu', 'JPG leda PNG photo matrame pettandi; screenshot kuda saripotundi.'),
    (('id adugutundi', 'aadhaar', 'id proof', 'identity'), 'ID adugutundi', 'Asalu site ne ani address chudandi. Meeku ishtam aithe akkade pettandi, ikkada pampakandi.'),
    (('phone number adugutundi',), 'Phone number adugutundi', 'Site ki matrame ivvandi. "Skip" unte adi nokkandi.'),
    (('desham ledu', 'india ledu', 'country not supported', 'not available in your country'), 'India ledu antundi', 'Vere desham rayakandi, adi tappu. "Eppudu adagoddu" nokkandi.'),
    (('bank reject', 'bank oppukoledu', 'invalid ifsc'), 'Bank details oppukoledu', 'Peru passbook lo unnatte undala chudandi. Number ikkada pampakandi.'),
    (('pending review', 'under review', 'review lo undi'), 'Review lo undi', 'Adi maamulu. Emi cheyakkarledu; konni rojulu pattochu.'),
    (('reject chesaru', 'rejected', 'not approved'), 'Kaadu annaru', 'Vaallu pampina reason maatalu ikkada paste cheyandi. Malli vente pettakandi.'),
    (('spam', 'too many', 'try again later'), 'Ekkuva sarlu antundi', 'Ee roju aa site lo aapeyandi. ' + WAIT),
    (('warning', 'virus', 'not secure', 'dangerous'), 'Danger ani chupistundi', STOP + ' Address photo ikkada pampandi.'),
    (('support call', 'call chesaru', 'phone chesaru'), 'Evaro call chesaru', 'Site vaallu eppudu call cheyaru. Code cheppakandi, call cut cheyandi.'),
    (('logout ayyindi', 'login page vastundi', 'sign in again'), 'Malli login adugutundi', 'Adi maamulu. Login ayyi, nenu ichina address malli teravandi.')]


def find(text):
    said = ' ' + ' '.join(re.sub(r"[^\w\s]", ' ', str(text or '').lower()).split()) + ' '
    if len(said) > 160:
        return None
    hits = [(len(w), n) for n, (words, _t, _d) in enumerate(CASES) for w in words if f' {w} ' in said]
    return CASES[max(hits)[1]] if hits else None


def answer(text):
    row = find(text)
    return f'{row[1]}:\n{row[2]}\nNext: /today (step malli chudataniki)' if row else ''
