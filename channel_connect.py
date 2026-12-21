"""Accept owner-authorized public-channel membership updates without enabling posts."""
import public_channel
import gumroad_autolist as auto


def receive(update, owner_id, db_path=None):
    event = update.get('my_chat_member') or {}
    chat = event.get('chat') or {}
    member = event.get('new_chat_member') or {}
    user = member.get('user') or {}
    name = '@'+str(chat.get('username') or '')
    if chat.get('type') != 'channel' or not public_channel.USERNAME.fullmatch(name):
        return ''
    if not user.get('is_bot') or str(user.get('username', '')).lower() != 'chilligavvabot':
        return ''
    connected = auto.get('connected_public_channel', '', db_path)
    status = member.get('status')
    if status == 'administrator' and member.get('can_post_messages') is True:
        # Membership sent by another admin must not hijack the owner's configured destination.
        if str((event.get('from') or {}).get('id')) != str(owner_id):
            return ''
        if connected == name.lower():
            return ''
        auto.put('public_channel', '', db_path)
        auto.put('connected_public_channel', name.lower(), db_path)
        auto.put('connected_public_channel_id', chat.get('id'), db_path)
        return 'Channel '+name+' connected ✅. Posts ON cheyalante: /channel on'
    if connected == name.lower() and (status != 'administrator' or member.get('can_post_messages') is not True):
        auto.put('public_channel', '', db_path)
        auto.put('connected_public_channel', '', db_path)
        auto.put('connected_public_channel_id', None, db_path)
        return 'Channel '+name+' admin access ledu; posts aapanu. /setup lo malli connect cheyandi.'
    return ''
