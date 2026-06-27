from socket import *
from threading import *
from datetime import datetime, date

server_IP = '0.0.0.0'
server_port = 7720

server_socket = socket(AF_INET, SOCK_STREAM)
server_socket.bind((server_IP, server_port))
server_socket.listen(5)

print(f"Server running on {server_IP}:{server_port}")

# Logged in users
clients = {}          # username -> socket
groups = {}           # groupname -> set(usernames)
lock = Lock()

# Simulated database
user_database = {
    "Chanel": "password123",
    "Rihanna": "password456",
    "Beyonce": "password789",
    "JayZ": "password000",
    "Kanye": "password111",
    "Drake": "password222"
}

# Predefined groups
groups["MusicLovers"] = {"Chanel", "Rihanna", "Beyonce"}
groups["HipHopFans"] = {"JayZ", "Kanye", "Drake"}
groups["AllStars"] = {"Chanel", "Rihanna", "Beyonce", "JayZ", "Kanye", "Drake"}


# ================= MESSAGE PARSER =================
def parse_message(raw_message):
    headers = {}
    lines = raw_message.splitlines()

    for line in lines:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip()] = value.strip()

    return headers


# ================= CLIENT HANDLER =================
def handle_client(client_socket):
    global clients, groups
    username = None

    try:
        while True:
            raw_message = client_socket.recv(2048).decode()

            if not raw_message:
                break

            raw_message = raw_message.strip()
            headers = parse_message(raw_message)

            msg_type = headers.get("Type")

            # ================= LOGIN =================
            if msg_type == "COMMAND" and headers.get("Command") == "LOGIN":

                login_username = headers.get("Username")
                login_password = headers.get("Password")

                if not login_username or not login_password:
                    client_socket.send("Login failed".encode())
                    continue

                with lock:

                    if login_username not in user_database:
                        client_socket.send("Login failed".encode())

                    elif user_database[login_username] != login_password:
                        client_socket.send("Login failed".encode())

                    elif login_username in clients:
                        client_socket.send("Login failed".encode())

                    else:
                        username = login_username
                        clients[username] = client_socket
                        client_socket.send("Login successful".encode())

                        print(f"{username} logged in")

            # ================= REQUIRE LOGIN =================
            elif username is None:
                continue

            # ================= JOIN GROUP =================
            elif msg_type == "COMMAND" and headers.get("Command") == "JOIN":

                groupname = headers.get("Group Name")

                if not groupname:
                    continue

                with lock:

                    if groupname not in groups:
                        groups[groupname] = set()

                    groups[groupname].add(username)

                print(f"{username} joined {groupname}")

            # ================= TEXT MESSAGE =================
            elif msg_type == "DATA" and headers.get("Data") == "TEXT":

                from_user = headers.get("From")
                to_user = headers.get("To")
                sequence_id = headers.get("SEQUENCE_ID")

                # Sender validation
                if from_user != username:
                    continue

                # Extract message body
                if "\n\n" in raw_message:
                    header_part, body = raw_message.split("\n\n", 1)
                else:
                    body = ""

                with lock:

                    # ===== PRIVATE MESSAGE =====
                    if to_user in clients:
                        try:
                            clients[to_user].send(raw_message.encode())
                        except:
                            print("Failed to send to", to_user)

                    # ===== GROUP MESSAGE =====
                    elif to_user in groups:

                        if username not in groups[to_user]:

                            error_msg = f"""Type: CONTROL
Control: ERROR
From: Server
To: {username}
ORG_SEQUENCE: {sequence_id}
Date: {date.today()}
Time: {datetime.now().time()}

You are not a member of this group."""

                            client_socket.send(error_msg.encode())

                        else:

                            print(f"{username} sending message to group {to_user}")

                            for member in groups[to_user]:

                                # Skip sender
                                if member == username:
                                    continue

                                # Send only to logged-in members
                                if member in clients:
                                    try:
                                        clients[member].send(raw_message.encode())
                                    except:
                                        print("Failed sending to", member)

                    # ===== USER OR GROUP NOT FOUND =====
                    else:

                        error_msg = f"""Type: CONTROL
Control: ERROR
From: Server
To: {username}
ORG_SEQUENCE: {sequence_id}
Date: {date.today()}
Time: {datetime.now().time()}

User or group not found.
Message not sent."""

                        client_socket.send(error_msg.encode())

    except Exception as e:
        print("Client error:", e)

    finally:

        if username:
            with lock:
                if username in clients:
                    del clients[username]

        client_socket.close()
        print(f"{username} disconnected")


# ================= ACCEPT CLIENTS =================
while True:
    client_socket, addr = server_socket.accept()
    print("Connection from", addr)

    client_thread = Thread(target=handle_client, args=(client_socket,))
    client_thread.daemon = True
    client_thread.start()