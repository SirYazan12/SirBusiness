"""Interactive creation only. No default founder password."""

from getpass import getpass

from server import accounts, store

if __name__ == "__main__":
    store.init()
    with store.connect() as c:
        if c.execute("SELECT 1 FROM members WHERE admin=1").fetchone():
            raise SystemExit("Local administrator exists.")
        alias = input(
            "Choose a fictional admin alias (3-28 letters, numbers or underscores): "
        )
        password = getpass("New local-only passphrase (at least 16 characters): ")
        if len(password) < 16 or password != getpass("Repeat: "):
            raise SystemExit("Invalid passphrase.")
        uid = accounts.register(
            c, accounts.Credentials(alias=alias, password=password), True
        )
        c.execute(
            "INSERT INTO admin_log(stamp,actor,event,subject) VALUES(?,?,'bootstrap',?)",
            (accounts.now(), uid, uid),
        )
