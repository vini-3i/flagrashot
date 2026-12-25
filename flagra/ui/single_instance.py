import getpass

from PySide6.QtNetwork import QLocalServer, QLocalSocket

NAME = f"flagrashot-painel-{getpass.getuser()}"


def ask_to_open():
    socket = QLocalSocket()
    socket.connectToServer(NAME)
    connected = socket.waitForConnected(500)
    if connected:
        socket.disconnectFromServer()
    return connected


def listen(parent, open_panel):
    server = QLocalServer(parent)
    server.setSocketOptions(QLocalServer.UserAccessOption)  # só o próprio usuário

    def received():
        while server.hasPendingConnections():
            server.nextPendingConnection().deleteLater()
        open_panel()

    server.newConnection.connect(received)
    server.listen(NAME)
    return server
