from email.utils import parseaddr

def parse_blocklist(value):
    if not value:
        return frozenset()

    addresses = {
        parseaddr(item.strip())[1].casefold()
        for item in value.split(",")
        if item.strip()
    }
    return frozenset(address for address in addresses if address)

def is_blocked_sender(sender, blocklist):
    address = parseaddr(sender or "")[1].casefold()
    return bool(address) and address in blocklist
