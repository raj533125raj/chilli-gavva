"""Reserve a daily send before contacting Telegram, independently of the state-save commit."""
import datetime
import os
from pathlib import Path
import re

import guardrails


def message_claim(day, digest, kind, db_path=None, env=None, api=None):
    """Independent at-most-once text and budget reservations, before Telegram.

    Existing workflow-token Git refs survive cancelled jobs and failed state
    commits. Local fsynced files survive database restore. Both store only a
    date and hash, never Telegram text or credentials. Uncertainty fails closed.
    """
    env = os.environ if env is None else env
    if datetime.date.fromisoformat(day).isoformat()!=day or not re.fullmatch('[a-f0-9]{64}',digest):
        raise ValueError('Invalid message receipt')
    if kind not in ('morning','evening','urgent'):
        raise ValueError('Invalid message kind')
    remote = api is not None or env.get('GITHUB_ACTIONS')=='true' or bool(env.get('GITHUB_TOKEN'))
    if remote:
        try:
            if api is None:
                from autofix import GitHub
                api=GitHub(env)
            head=api.call('GET','/git/ref/heads/main')['object']['sha']
            def reserve(key):
                reference='refs/tags/robot-message/'+day+'/'+key
                try:
                    reply=api.call('POST','/git/refs',{'ref':reference,'sha':head})
                    return reply.get('ref')==reference
                except Exception:
                    # Only a confirmed existing ref permits trying the next
                    # urgent slot. An ambiguous write consumes this reservation.
                    reply=api.call('GET','/git/ref/tags/robot-message/'+day+'/'+key)
                    if reply.get('ref')==reference:return False
                    raise
        except Exception:
            return False
    else:
        directory=Path(str(db_path or guardrails.DB_PATH)+'.message-receipts')/day
        def reserve(key):
            directory.mkdir(parents=True,exist_ok=True)
            try:
                with (directory/key).open('x',encoding='utf-8') as handle:
                    handle.write(day+'\n');handle.flush();os.fsync(handle.fileno())
            except FileExistsError:
                return False
            fd=os.open(directory,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
            return True
    try:
        if not reserve('text-'+digest):return False
        slots=['urgent-'+str(i) for i in range(1,5)] if kind=='urgent' else [kind]
        return any(reserve(slot) for slot in slots)
    except Exception:
        return False


def confirm_message(day,digest,db_path=None,env=None,api=None):
    """Record only Telegram-confirmed deliveries in the independent ledger."""
    env=os.environ if env is None else env
    if datetime.date.fromisoformat(day).isoformat()!=day or not re.fullmatch('[a-f0-9]{64}',digest):return False
    try:
        if api is not None or env.get('GITHUB_ACTIONS')=='true' or env.get('GITHUB_TOKEN'):
            if api is None:
                from autofix import GitHub
                api=GitHub(env)
            head=api.call('GET','/git/ref/heads/main')['object']['sha']
            ref='refs/tags/robot-message/'+day+'/sent-'+digest
            return api.call('POST','/git/refs',{'ref':ref,'sha':head}).get('ref')==ref
        directory=Path(str(db_path or guardrails.DB_PATH)+'.message-receipts')/day
        directory.mkdir(parents=True,exist_ok=True)
        with (directory/('sent-'+digest)).open('w',encoding='utf-8') as handle:
            handle.write(day+'\n');handle.flush();os.fsync(handle.fileno())
        return True
    except Exception as exc:
        print(f'Message receipt not saved: {type(exc).__name__}')
        return False


def confirmed_messages(day,db_path=None,env=None,api=None):
    """Return confirmed hashes across both senders; unavailable stays unknown."""
    env=os.environ if env is None else env
    try:
        if api is not None or env.get('GITHUB_ACTIONS')=='true' or env.get('GITHUB_TOKEN'):
            if api is None:
                from autofix import GitHub
                api=GitHub(env)
            prefix='refs/tags/robot-message/'+day+'/sent-'
            rows=api.call('GET','/git/matching-refs/tags/robot-message/'+day+'/sent-')
            if not isinstance(rows,list):return None
            return {r['ref'][len(prefix):] for r in rows if isinstance(r,dict) and
                    str(r.get('ref','')).startswith(prefix) and re.fullmatch('[a-f0-9]{64}',r['ref'][len(prefix):])}
        directory=Path(str(db_path or guardrails.DB_PATH)+'.message-receipts')/day
        return {p.name[5:] for p in directory.glob('sent-*') if re.fullmatch('[a-f0-9]{64}',p.name[5:])}
    except Exception:return None


def claim(day, db_path=None, env=None, api=None):
    """At most one sender wins. An uncertain reservation always suppresses the send.

    CI atomically creates a date-only GitHub receipt tag using the existing workflow token.
    Local runs use an exclusive, fsynced receipt beside their database. Neither holds chat data.
    Receipts are retained even if Telegram fails: delivery may have succeeded before a timeout.
    """
    env = os.environ if env is None else env
    if datetime.date.fromisoformat(day).isoformat() != day:
        raise ValueError("Invalid daily report date")
    if api is not None or env.get("GITHUB_ACTIONS") == "true" or env.get("GITHUB_TOKEN"):
        try:
            if api is None:
                from autofix import GitHub
                api = GitHub(env)
            head = api.call("GET", "/git/ref/heads/main")
            reference = "refs/tags/robot-daily-report/" + day
            result = api.call("POST", "/git/refs", {"ref": reference, "sha": head["object"]["sha"]})
            return result.get("ref") == reference
        except Exception:
            # Existing tag, permissions error or ambiguous timeout: do not send.
            return False
    directory = Path(str(db_path or guardrails.DB_PATH) + ".daily-receipts")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with (directory / day).open("x", encoding="utf-8") as handle:
            handle.write(day + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        # Make the new directory entry durable before the outbound request, too.
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return True
    except OSError:
        return False
