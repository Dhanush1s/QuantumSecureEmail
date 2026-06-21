from django.shortcuts import render, redirect
from django.http import HttpResponse
from datetime import datetime
import pymysql
import os

from QuantumEncryption import computeQuantumKeys, quantumEncryptMessage, quantumDecryptMessage


# ---------------- DATABASE CONNECTION ----------------

def get_db_connection():
    return pymysql.connect(
        host='127.0.0.1',
        port=3306,
        user='root',
        password='root',
        database='SecureEmail',
        charset='utf8'
    )


# ---------------- BASIC PAGES ----------------

def index(request):
    return render(request, 'index.html')


def UserLogin(request):
    return render(request, 'UserLogin.html')


def Register(request):
    return render(request, 'Register.html')


# ---------------- LOGOUT ----------------

def Logout(request):
    request.session.flush()
    return render(request, 'index.html', {'data': 'Logged out successfully'})


# ---------------- USER REGISTER ----------------

def isUserExists(username):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT * FROM user_signup WHERE username=%s",
            (username,)
        )
        user = cursor.fetchone()
        return user is not None
    finally:
        connection.close()


def RegisterAction(request):
    if request.method == 'POST':
        username = request.POST.get('t1')
        password = request.POST.get('t2')
        contact = request.POST.get('t3')
        email = request.POST.get('t4')
        address = request.POST.get('t5')

        if isUserExists(username):
            return render(
                request,
                'Register.html',
                {'data': 'Given username already exists'}
            )

        connection = get_db_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO user_signup(username, password, phone_no, email, address)
                VALUES(%s, %s, %s, %s, %s)
                """,
                (username, password, contact, email, address)
            )
            connection.commit()

            return render(
                request,
                'Register.html',
                {'data': 'Signup successful. You can login now.'}
            )

        except Exception as e:
            return render(
                request,
                'Register.html',
                {'data': 'Error in signup process: ' + str(e)}
            )

        finally:
            connection.close()

    return render(request, 'Register.html')


# ---------------- USER LOGIN ----------------

def checkUser(uname, password):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT * FROM user_signup
            WHERE username=%s AND password=%s
            """,
            (uname, password)
        )
        user = cursor.fetchone()

        if user:
            return True
        return False

    finally:
        connection.close()


def UserLoginAction(request):
    if request.method == 'POST':
        username = request.POST.get('t1')
        password = request.POST.get('t2')

        if checkUser(username, password):
            request.session['username'] = username
            return render(
                request,
                'UserScreen.html',
                {'data': 'Welcome ' + username}
            )
        else:
            return render(
                request,
                'UserLogin.html',
                {'data': 'Invalid login details'}
            )

    return render(request, 'UserLogin.html')


# ---------------- COMPOSE MAIL PAGE ----------------

def ComposeMail(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    username = request.session.get('username')

    output = '<tr><td>Receiver</td><td><select name="t1" required>'

    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT username FROM user_signup")
        users = cursor.fetchall()

        for user in users:
            if user[0] != username:
                output += '<option value="' + user[0] + '">' + user[0] + '</option>'

        output += '</select></td></tr>'

    finally:
        connection.close()

    return render(request, 'ComposeMail.html', {'data1': output})


# ---------------- COMPOSE MAIL ACTION ----------------

def ComposeMailAction(request):
    if request.method == 'POST':

        if 'username' not in request.session:
            return render(
                request,
                'UserLogin.html',
                {'data': 'Please login first'}
            )

        sender = request.session.get('username')
        receiver = request.POST.get('t1')
        subject = request.POST.get('t2')
        message = request.POST.get('t3')
        today = str(datetime.now())

        # Attachment is optional
        filename = ""
        file_data = b""

        if 't4' in request.FILES:
            uploaded_file = request.FILES['t4']
            filename = uploaded_file.name
            file_data = uploaded_file.read()

        connection = get_db_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("SELECT MAX(mail_id) FROM emails")
            result = cursor.fetchone()

            if result[0] is not None:
                mail_id = result[0] + 1
            else:
                mail_id = 1

            file_folder = "EmailApp/static/files"

            if not os.path.exists(file_folder):
                os.makedirs(file_folder)

            message_file_path = file_folder + "/" + str(mail_id) + ".txt"

            # Generate encryption key
            if filename != "":
                key = computeQuantumKeys(file_data)
            else:
                key = computeQuantumKeys(message.encode())

            # Encrypt message
            quantumEncryptMessage(
                message.encode(),
                key,
                message_file_path
            )

            # Encrypt attachment only if uploaded
            if filename != "":
                attachment_file_path = file_folder + "/" + filename

                quantumEncryptMessage(
                    file_data,
                    key,
                    attachment_file_path
                )

            cursor.execute(
                """
                INSERT INTO emails
                (mail_id, sender_name, receiver_name, send_date, subject, attached_file)
                VALUES(%s, %s, %s, %s, %s, %s)
                """,
                (mail_id, sender, receiver, today, subject, filename)
            )

            connection.commit()

            return render(
                request,
                'UserScreen.html',
                {'data': 'Message successfully encrypted and sent to ' + receiver}
            )

        except Exception as e:
            return render(
                request,
                'UserScreen.html',
                {'data': 'Error while sending email: ' + str(e)}
            )

        finally:
            connection.close()

    return render(request, 'ComposeMail.html')


# ---------------- HELPER FUNCTION ----------------

def getEncrypted(path):
    try:
        with open(path, "rb") as file:
            data = file.read()
        return data[0:40]
    except:
        return b'File not found'


# ---------------- VIEW ALL EMAILS ----------------

def ViewEmail(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    username = request.session.get('username')

    output = """
    <table class="mail-table">
    <tr>
        <th>Mail ID</th>
        <th>Sender</th>
        <th>Receiver</th>
        <th>Date</th>
        <th>Subject</th>
        <th>Encrypted Message</th>
        <th>Decrypt Message</th>
        <th>Download Attachment</th>
    </tr>
    """

    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT * FROM emails
            WHERE sender_name=%s OR receiver_name=%s
            ORDER BY mail_id DESC
            """,
            (username, username)
        )

        emails = cursor.fetchall()

        for email in emails:
            mail_id = str(email[0])
            sender = str(email[1])
            receiver = str(email[2])
            date = str(email[3])
            subject = str(email[4])
            attachment = str(email[5])

            encrypted_message = str(
                getEncrypted("EmailApp/static/files/" + mail_id + ".txt")
            )

            output += """
            <tr>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td><a class="table-btn" href="DecryptMessage?msgid={}">Decrypt</a></td>
                <td><a class="table-btn" href="DownloadAction?filename={}">Download</a></td>
            </tr>
            """.format(
                mail_id,
                sender,
                receiver,
                date,
                subject,
                encrypted_message,
                mail_id,
                attachment
            )

    finally:
        connection.close()

    output += "</table>"

    return render(request, 'UserScreen.html', {'data': output})


# ---------------- INBOX ----------------

def Inbox(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    username = request.session.get('username')

    output = """
    <h2>Inbox</h2>
    <table class="mail-table">
    <tr>
        <th>Mail ID</th>
        <th>Sender</th>
        <th>Date</th>
        <th>Subject</th>
        <th>Decrypt Message</th>
        <th>Download Attachment</th>
    </tr>
    """

    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT * FROM emails
            WHERE receiver_name=%s
            ORDER BY mail_id DESC
            """,
            (username,)
        )

        emails = cursor.fetchall()

        for email in emails:
            output += """
            <tr>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td><a class="table-btn" href="DecryptMessage?msgid={}">Decrypt</a></td>
                <td><a class="table-btn" href="DownloadAction?filename={}">Download</a></td>
            </tr>
            """.format(
                email[0],
                email[1],
                email[3],
                email[4],
                email[0],
                email[5]
            )

    finally:
        connection.close()

    output += "</table>"

    return render(request, 'UserScreen.html', {'data': output})


# ---------------- SENT MAIL ----------------

def SentMail(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    username = request.session.get('username')

    output = """
    <h2>Sent Mail</h2>
    <table class="mail-table">
    <tr>
        <th>Mail ID</th>
        <th>Receiver</th>
        <th>Date</th>
        <th>Subject</th>
        <th>Decrypt Message</th>
        <th>Download Attachment</th>
    </tr>
    """

    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT * FROM emails
            WHERE sender_name=%s
            ORDER BY mail_id DESC
            """,
            (username,)
        )

        emails = cursor.fetchall()

        for email in emails:
            output += """
            <tr>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td>{}</td>
                <td><a class="table-btn" href="DecryptMessage?msgid={}">Decrypt</a></td>
                <td><a class="table-btn" href="DownloadAction?filename={}">Download</a></td>
            </tr>
            """.format(
                email[0],
                email[2],
                email[3],
                email[4],
                email[0],
                email[5]
            )

    finally:
        connection.close()

    output += "</table>"

    return render(request, 'UserScreen.html', {'data': output})


# ---------------- DECRYPT MESSAGE ----------------

def DecryptMessage(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    mail_id = request.GET.get('msgid')

    try:
        plain_text = quantumDecryptMessage(
            "EmailApp/static/files/" + mail_id + ".txt"
        )

        return render(
            request,
            'UserScreen.html',
            {'data': 'Decrypted Message: ' + plain_text.decode()}
        )

    except Exception as e:
        return render(
            request,
            'UserScreen.html',
            {'data': 'Error while decrypting message: ' + str(e)}
        )


# ---------------- DOWNLOAD ATTACHMENT ----------------

def DownloadAction(request):
    if 'username' not in request.session:
        return render(
            request,
            'UserLogin.html',
            {'data': 'Please login first'}
        )

    filename = request.GET.get('filename')

    try:
        content = quantumDecryptMessage(
            "EmailApp/static/files/" + filename
        )

        response = HttpResponse(
            content,
            content_type='application/force-download'
        )

        response['Content-Disposition'] = 'attachment; filename=' + filename
        return response

    except Exception as e:
        return render(
            request,
            'UserScreen.html',
            {'data': 'Error while downloading attachment: ' + str(e)}
        )