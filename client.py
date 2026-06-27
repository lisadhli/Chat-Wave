from socket import *
from datetime import date, datetime
from sys import *
from threading import Thread

server_IP = '127.0.0.1'
server_port = 7720

# Connect to server
client_socket = socket(AF_INET, SOCK_STREAM)
client_socket.connect((server_IP, server_port))

print(f'Connected to server at {server_IP}:{server_port}')

# Track logged in user and message sequence
currentUser = None
sequenceID = 1
ongoing_convo = None
convo_type = None   # "user" or "group"

# ================= BUILD LOGIN MESSAGE =================
def build_loginMessage(username, password, sequenceID):
    message = f"""Type: COMMAND
Command: LOGIN
From: {username}
SEQUENCE_ID: {sequenceID}
Date: {date.today()}
Time: {datetime.now().time()}

Username: {username}
Password: {password}"""
    return message


# ================= BUILD TEXT MESSAGE =================
def build_textMessage(fromUser, toUser, sequenceID, textData):
    message = f"""Type: DATA
Data: TEXT
From: {fromUser}
To: {toUser}
Date: {date.today()}
Time: {datetime.now().time()}
SEQUENCE_ID: {sequenceID}

{textData}"""
    return message


# ================= LOGIN =================
print("LOGIN")
username = input("Username: ")
password = input("Password: ")

loginMessage = build_loginMessage(username, password, sequenceID)
client_socket.send(loginMessage.encode())
sequenceID += 1

serverResponse = client_socket.recv(2048).decode().strip()

if serverResponse == "Login successful":
    print("Login successful!")
    currentUser = username
else:
    print("Login failed.")
    client_socket.close()
    exit()


# ================= RECEIVE MESSAGES =================
def receive_messages():
    global ongoing_convo
    global convo_type

    while True:
        try:
            raw_message = client_socket.recv(2048).decode().strip()

            if not raw_message:
                print("Server closed connection.")
                break

            parts = raw_message.split("\n\n", 1)
            if len(parts) < 2:
                continue

            header_lines = parts[0].splitlines()
            text_body = parts[1]

            from_user = None
            to_user = None

            for line in header_lines:
                if line.startswith("From:"):
                    from_user = line.split(":",1)[1].strip()
                if line.startswith("To:"):
                    to_user = line.split(":",1)[1].strip()

            # ===== PRIVATE CHAT =====
            if convo_type == "user":
                if from_user == ongoing_convo:
                    print(f"\n{from_user}: {text_body}")
                    print("You: ", end="", flush=True)

            # ===== GROUP CHAT =====
            elif convo_type == "group":
                if to_user == ongoing_convo:
                    print(f"\n{from_user}: {text_body}")
                    print("You: ", end="", flush=True)

            # ===== NOT IN ACTIVE CHAT =====
            else:
                print(f"\n[New message from {from_user}]: {text_body}")
                print("Menu choice: ", end="", flush=True)

        except Exception as e:
            print("Connection error:", e)
            break


# Start receiver thread
receive_thread = Thread(target=receive_messages)
receive_thread.daemon = True
receive_thread.start()


# ================= MENU =================
while True:

    print("\nMENU")
    print("1. Send a message to another user")
    print("2. Send a message to a group chat")
    print("3. Join a group chat")
    print("4. Logout")

    choice = input("Enter your choice: ")

    # ===== PRIVATE MESSAGE =====
    if choice == '1':

        recipient = input("Enter the recipient username: ")

        ongoing_convo = recipient
        convo_type = "user"

        print(f"\nChatting with {recipient}. Type 'exit' to return.\n")

        while True:

            textData = input("You: ")

            if textData.lower() == "exit":
                ongoing_convo = None
                convo_type = None
                print("Returning to menu.")
                break

            textMessage = build_textMessage(currentUser, recipient, sequenceID, textData)
            client_socket.send(textMessage.encode())

            sequenceID += 1


    # ===== GROUP MESSAGE =====
    elif choice == '2':

        groupName = input("Enter group name: ")

        ongoing_convo = groupName
        convo_type = "group"

        print(f"\nChatting in group {groupName}. Type 'exit' to return.\n")

        while True:

            textData = input("You: ")

            if textData.lower() == "exit":
                ongoing_convo = None
                convo_type = None
                print("Returning to menu.")
                break

            textMessage = build_textMessage(currentUser, groupName, sequenceID, textData)
            client_socket.send(textMessage.encode())

            sequenceID += 1


    # ===== JOIN GROUP =====
    elif choice == '3':

        groupName = input("Enter group name to join: ")

        joinMessage = f"""Type: COMMAND
Command: JOIN
From: {currentUser}
SEQUENCE_ID: {sequenceID}
Date: {date.today()}
Time: {datetime.now().time()}

Group Name: {groupName}"""

        client_socket.send(joinMessage.encode())
        sequenceID += 1

        print(f"Joined group {groupName}")


    # ===== LOGOUT =====
    elif choice == '4':

        print("Logging out...")
        client_socket.close()
        break


    else:
        print("Invalid choice.")