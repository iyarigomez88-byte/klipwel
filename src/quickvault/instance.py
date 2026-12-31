"""User-scoped local IPC. Only a connection/acknowledgment, never vault contents."""
import hashlib
import os
from PySide6.QtNetwork import QLocalServer, QLocalSocket

def server_name(root):
    digest = hashlib.sha256(os.path.normcase(str(root.resolve())).encode("utf-8")).hexdigest()[:32]
    return "BlackMamba.QuickVault." + digest

def request_show(name, timeout=3500):
    """Allow the primary a short startup grace period before reporting failure."""
    import time
    deadline=time.monotonic()+max(0,timeout)/1000
    while time.monotonic()<deadline:
        sock=QLocalSocket()
        remaining=lambda: max(1, int((deadline-time.monotonic())*1000))
        sock.connectToServer(name)
        if sock.waitForConnected(min(250,remaining())):
            # A connection signals show; don't reconnect after it was delivered.
            if not sock.bytesAvailable():
                sock.waitForReadyRead(remaining())
            ok=bytes(sock.readAll())==b"OK"
            sock.abort()
            return ok
        sock.abort()
        time.sleep(min(0.10,max(0,deadline-time.monotonic())))
    return False

def start_server(name, on_show, parent=None):
    server = QLocalServer(parent)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    def handle():
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()
            if sock is None:
                continue
            try:
                on_show()
                sock.write(b"OK")
                sock.flush()
            finally:
                sock.disconnected.connect(sock.deleteLater)
                sock.disconnectFromServer()
                if sock.state() == QLocalSocket.LocalSocketState.UnconnectedState:
                    sock.deleteLater()
    server.newConnection.connect(handle)
    if not server.listen(name):
        server.deleteLater()
        return None
    return server
