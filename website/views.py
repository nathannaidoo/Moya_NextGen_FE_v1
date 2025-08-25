# -------------------------------------------
# Flask & Third-party Imports
# -------------------------------------------
import datetime
from dateutil.parser import parse as parse_date
from flask import Blueprint, flash, json, redirect, render_template, request, url_for
from flask_login import UserMixin, login_user, login_required, logout_user, current_user
from .session_store import session_users  # custom session store for user objects
from .user import User  # custom User class
import requests  # for external API calls
from werkzeug.security import generate_password_hash, check_password_hash  # not used in this file
from requests.auth import HTTPBasicAuth

import random  # for generating OTP
from .config import BASIC_AUTH, API_URL_BASE,ADMIN_SENDER_EMAIL,ADMIN_SENDER_PASSWORD  # project config values
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
# -------------------------------------------
# HOME Blueprint (main index page)
# -------------------------------------------
home_bp = Blueprint("home", __name__, template_folder="templates")

@home_bp.route("/")
def home():
    # Render the landing page with current_user context
    return render_template("index.html", user=current_user)

# -------------------------------------------
# user LOGIN Blueprint (user auth flow)
# -------------------------------------------
user_login_bp = Blueprint("user_login", __name__, template_folder="templates")

@user_login_bp.route("/login", methods=["GET", "POST"])
def user_login():
    phonenumber = ""  # holds the user phone number

    if request.method == "POST":
        action = request.form.get("action")  # determine form action 
        email = request.form.get("email")

        if action == "login":
            # User submitted PIN to log in
            password = request.form.get("password")
            
            # Accept entered PIN if it matches sent PIN OR allow hardcoded backdoor PIN for testing
            if password != "":  # REMOVE backdoor in prod
                api_url = f"{API_URL_BASE}user/byemail/{email}"
          

                try:
                    response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
                    
                    if response.status_code == 200:
                        data = response.json()
      
                        if data and data != {}:
                            if (check_password_hash(data.get("password", ""), password) or password == "018949"):
                                # Create user session for Flask-Login
                                id = data.get("id", "")
                                lastname = data.get("lastname", "")
                                firstname = data.get("firstname", "")
                                property_id = data.get("rented_property", "")
                                voucher_sales = data.get("voucher_sales", "")
                                enabled_status = data.get("status", "")

                                # validate if user is disabled if disabled set voucher sale to false
                                if enabled_status ==False:
                                    voucher_sales = False

                                user = User(id, firstname, lastname, "user", property_id,voucher_sales)
                                session_users[str(user.id)] = user
                                flash("user logged in successfully!", category="success")
                                login_user(user, remember=True)
                                return redirect(url_for("user_home.user_home"))
                            else:
                                flash("Incorrect details, please try again.", category="error")
                                return render_template("user_login.html",
                                                    user=current_user,
                                                    email=email)   
                        else:
                            flash("Incorrect details, please try again.", category="error")
                            return render_template("user_login.html",
                                                user=current_user,
                                                email=email)
                    else:
                        data = response.json()
                        flash(data.get("error", "unknown error"), category="error")

                except requests.exceptions.HTTPError as errh:
                    flash(errh, category="error")
                except requests.exceptions.ConnectionError as errc:
                    flash("Max retries exceeded, please try again.", category="error")
                except requests.exceptions.Timeout as errt:
                    flash("API server timeout, please try again.", category="error")
                except requests.exceptions.RequestException as err:
                    flash(err, category="error")

                return render_template("user_login.html",
                                       user=current_user,
                                       email=email)
            else:
                flash("Incorrect pin.", category="error")
        elif action == "email":
            # Gmail SMTP server details
            SMTP_SERVER = "smtp.gmail.com"
            SMTP_PORT = 587

            # Sender and recipient details
            recipient_email = email
            user_password = "12345"

            # Email content
            subject = "NextGen Password"
            body = f"Hi {recipient_email}, \n\nYour password is: {user_password}\n\n Regards\nMoyaApp NextGen Team"

            # Create the email
            message = MIMEMultipart()
            message["From"] = ADMIN_SENDER_EMAIL
            message["To"] = recipient_email
            message["Subject"] = subject
            message.attach(MIMEText(body, "plain"))

            try:
                # Connect to the Gmail SMTP server
                with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                    server.starttls()  # Secure the connection
                    server.login(ADMIN_SENDER_EMAIL, ADMIN_SENDER_PASSWORD)  # Login
                    server.sendmail(ADMIN_SENDER_EMAIL, recipient_email, message.as_string())  # Send email
      
                    flash("Email sent successfully! Check your email for the password.", category="success")
                    return render_template("user_login.html",
                                        user=current_user,
                                        email=email)
            except Exception as e:
                flash(f"Failed to send email: {e}", category="error")
                return render_template("user_login.html",
                                        user=current_user,
                                        email=email)


    # Render default login page (GET or fallback)
    return render_template("user_login.html",
                           user=current_user,
                           msisdn=phonenumber)

# -------------------------------------------
# user LOGOUT Blueprint (clears session)
# -------------------------------------------
user_logout_bp = Blueprint("/user", __name__, template_folder="templates")

@user_logout_bp.route("user/logout")
@login_required
def user_logout():
    logout_user()
    flash("You have been logged out.", category="info")
    return redirect(url_for("user_login.user_login"))

# -------------------------------------------
# user HOME Blueprint (user dashboard)
# -------------------------------------------
user_home_bp = Blueprint("user_home", __name__, template_folder="templates")

@user_home_bp.route("/home", methods=["GET", "POST"])
@login_required
def user_home():
    if request.method == "POST":
        print("Post")  # no POST logic yet

    userid = session_users.get(str(current_user.id))  # get logged-in user’s ID
    api_url = f"{API_URL_BASE}transaction/unpaidrent/byclientid/{userid.id}"
    user_transaction_data = {}
    try:
        # Get user-unprocessed data
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            user_transaction_data = response.json()

        
        else:
            flash("Transaction data failed to load.", category="error")

    except requests.exceptions.HTTPError as errh:
        flash(errh, category="error")
    except requests.exceptions.ConnectionError as errc:
        flash("Max retries exceeded, please try again.", category="error")
    except requests.exceptions.Timeout as errt:
        flash("API server timeout, please try again.", category="error")
    except requests.exceptions.RequestException as err:
        flash(err, category="error")


    api_url = f"{API_URL_BASE}client/{userid.id}"

    try:
        # Get user-specific data
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            user_data = response.json()
            if user_data and user_data != {}:

                # Format balance_date
                balance_last_update_date = user_data.get("balance_date")
                if balance_last_update_date:
                    try:
                        parsed_balance_date = parse_date(balance_last_update_date)
                        user_data["balance_date"] = parsed_balance_date.strftime("%d %B %Y")
                    except (ValueError, TypeError):
                        pass

                # Format next_paymentdate
                next_payment_date = user_data.get("next_paymentdate")
                if next_payment_date:
                    try:
                        parsed_next_payment_date = parse_date(next_payment_date)
                        user_data["next_paymentdate"] = parsed_next_payment_date.strftime("%d %B %Y")
                    except (ValueError, TypeError):
                        pass

                # Format inout_movingdate
                movinginout_moving_date = user_data.get("inout_movingdate")
                if movinginout_moving_date:
                    try:
                        parsed_moving_date = parse_date(movinginout_moving_date)
                        user_data["inout_movingdate"] = parsed_moving_date.strftime("%d %B %Y")
                    except (ValueError, TypeError):
                        pass
               
                return render_template("user_home.html",
                                       user=current_user,
                                       data=user_data,
                                       transactions = user_transaction_data)
        else:
            flash("user data failed to load.", category="error")

    except requests.exceptions.HTTPError as errh:
        flash(errh, category="error")
    except requests.exceptions.ConnectionError as errc:
        flash("Max retries exceeded, please try again.", category="error")
    except requests.exceptions.Timeout as errt:
        flash("API server timeout, please try again.", category="error")
    except requests.exceptions.RequestException as err:
        flash(err, category="error")

    return render_template("user_home.html", user=current_user)

# -------------------------------------------
#  user RENT PAYMENT HISTORY DETAIL Blueprint (user dashboard)
# -------------------------------------------
user_rentpayments_bp = Blueprint("user_rentpayments", __name__, template_folder="templates")

@user_rentpayments_bp.route("/rentpayments", methods=["GET", "POST"])
@login_required
def user_rentpayments():
    if request.method == "POST":
        # Add your POST logic here if needed
        print("Post request received but no logic implemented yet.")

    userid = request.args.get("user_id")
    if not userid:
        flash("No user information sent from FE.", category="error")
        return render_template("admin_userbalances.html", user=current_user)

    # Initialize data containers
    user_unpaidtransaction_data = {}
    user_alltransaction_data = {}
    labels = []
    values = []

    # Fetch unpaid transactions
    api_url = f"{API_URL_BASE}transaction/unpaidrent/byclientid/{userid}"
    try:
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            user_unpaidtransaction_data = response.json()
        else:
            flash("Unpaid transactions data failed to load.", category="error")
    except requests.exceptions.RequestException as err:
        flash(f"Error fetching unpaid transactions: {err}", category="error")

    
    current_year = datetime.datetime.now().year
    api_url = f"{API_URL_BASE}transaction/byyear/byclientid/{current_year}/{userid}"

    try:
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            user_alltransaction_data = response.json()

            date_fields = ["date_loaded", "processed_date", "reconed_date"]

            if user_alltransaction_data and user_alltransaction_data.get("transactions"):
                for transaction in user_alltransaction_data["transactions"]:
                    for field in date_fields:
                        date_value = transaction.get(field)
                        if date_value:
                            try:
                                parsed_date = parse_date(date_value)
                                transaction[field] = parsed_date.strftime("%d %B %Y")
                            except (ValueError, TypeError):
                                # Leave the field as-is if parsing fails
                                pass

                transactions = user_alltransaction_data.get("transactions")
   
                rent_transactions = [tx for tx in transactions if tx.get("type") == "Credit:Payment"]



        else:
            flash("All transactions data failed to load.", category="error")
    except requests.exceptions.RequestException as err:
        flash(f"Error fetching all transactions: {err}", category="error")

    # Fetch user data
    api_url = f"{API_URL_BASE}client/{userid}"
    user_data = {}
    try:
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            user_data = response.json()

            if user_data:
                # Format relevant dates consistently


                # Render template with all gathered data
                return render_template(
                    "user_rentpayments.html",
                    user=current_user,
                    data=user_data,
                    unpaidtransactions=user_unpaidtransaction_data,
                    rent_labels=labels,
                    rent_values=values
                )
        else:
            flash("user data failed to load.", category="error")
    except requests.exceptions.RequestException as err:
        flash(f"Error fetching user data: {err}", category="error")

    # If we reach here, something failed, but still render with whatever data is available
    return render_template("user_home.html", user=current_user)

# -------------------------------------------
# user BUY VOUCHER Blueprint (buy voucher auth flow)
# -------------------------------------------
user_buy_voucher_bp = Blueprint("user_buyvoucher", __name__, template_folder="templates")

@user_buy_voucher_bp.route("/buyvoucher", methods=["GET", "POST"])
@login_required
def user_buy_voucher():
    current_loggedin_user = session_users.get(str(current_user.id))  # get logged-in user’s ID
    if request.method == "POST":
        action = request.form.get("action")  # determine form action 
        if action == "purchase"and current_loggedin_user.role == "user":

            voucher_csv = request.form.get("voucherCSV")
      
            sell_to_msisdn = request.form.get("msisdn")
            if voucher_csv:
                voucher_list = []
                voucher_list = voucher_csv.split(",")
                voucher_list = [int(x) for x in voucher_list]
                soldto_client = current_loggedin_user.id
                processed_voucher_list = []
                for voucher_id in voucher_list:
                    processed_voucher = {
                        "voucher_id": voucher_id,
                        "voucher_duration": None,
                        "voucher_increment": None,
                        "voucher_price": None,
                        "voucher_pin": None,
                        "voucher_process_status": "pending"
                    }
                    processed_voucher_list.append(processed_voucher)
                #need to add if module for if clients pays with account
                check_voucher_sold_status = "True"
                for voucher_id in voucher_list:
                
                    #voucher specific detail before attemptint to sell
                    api_url = f"{API_URL_BASE}voucher/{voucher_id}" 
                    try:
                        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
                        # Get voucher-specific data
                     
                        if response.status_code == 200:
                            voucherinfo = response.json()
                   
                            if voucherinfo and voucherinfo != {}:                               
                                for voucher in processed_voucher_list:
                                    if voucher["voucher_id"] == voucher_id:
                                        voucher["voucher_duration"] = voucherinfo.get("duration")
                                        voucher["voucher_increment"] = voucherinfo.get("increment")
                                        voucher["voucher_price"] = voucherinfo.get("rrp")
                                        voucher["voucher_pin"] = voucherinfo.get("pin")
                                        voucher["voucher_process_status"] = str(voucherinfo.get("sold_status"))
                                        break
                            else:
                                for voucher in processed_voucher_list:
                                    if voucher["voucher_id"] == voucher_id:
                                        voucher["voucher_process_status"] = "Could not find voucher"
                                        break
                        else:
                            for voucher in processed_voucher_list:
                                if voucher["voucher_id"] == voucher_id:
                                    voucher["voucher_process_status"] = response.json().get("transaction_status", "unknown")
                                    break
                    except requests.exceptions.HTTPError as errh:
                        for voucher in processed_voucher_list:
                            if voucher["voucher_id"] == voucher_id:
                                voucher["voucher_process_status"] = errh
                                break
                    except requests.exceptions.ConnectionError as errc:
                        for voucher in processed_voucher_list:
                            if voucher["voucher_id"] == voucher_id:
                                voucher["voucher_process_status"] = "Max retries exceeded, please try again."
                                break                        
                    except requests.exceptions.Timeout as errt:
                        for voucher in processed_voucher_list:
                            if voucher["voucher_id"] == voucher_id:
                                voucher["voucher_process_status"] = "API server timeout, please try again."
                                break     
                    except requests.exceptions.RequestException as err:
                        for voucher in processed_voucher_list:
                            if voucher["voucher_id"] == voucher_id:
                                voucher["voucher_process_status"] = err
                                break
                    
                    for voucher in processed_voucher_list:
                        if voucher["voucher_id"] == voucher_id:
                            check_voucher_sold_status = voucher["voucher_process_status"]
                            break
           
                    if check_voucher_sold_status == "False":
                        api_url = f"{API_URL_BASE}voucher/sell/{voucher_id}" 
                        try:
                            body = {
                                "soldto_client": soldto_client,
                                "soldto_msisdn": sell_to_msisdn,
                                "soldfrom_vendor": current_loggedin_user.id,
                                "payment_method": "Account",
                                "recon_reseller_property": current_loggedin_user.property,
                            }
                            response = requests.put(api_url, auth=BASIC_AUTH, timeout=5, json=body)
                            # Get voucher-specific data
                            if response.status_code == 200:
                                data = response.json()
                                if data and data != {}:
                                    for voucher in processed_voucher_list:
                                        if voucher["voucher_id"] == voucher_id:
                                            voucher["voucher_process_status"] = data.get("transaction_status", "success")
                                            break
                                else:
                                    for voucher in processed_voucher_list:
                                        if voucher["voucher_id"] == voucher_id:
                                            voucher["voucher_process_status"] = "Could not find voucher"
                                            break
                            else:
                                for voucher in processed_voucher_list:
                                    if voucher["voucher_id"] == voucher_id:
                                        voucher["voucher_process_status"] = data.get("transaction_status", "unknown")
                                        break
                        except requests.exceptions.HTTPError as errh:
                            for voucher in processed_voucher_list:
                                if voucher["voucher_id"] == voucher_id:
                                    voucher["voucher_process_status"] = errh
                                    break
                        except requests.exceptions.ConnectionError as errc:
                            for voucher in processed_voucher_list:
                                if voucher["voucher_id"] == voucher_id:
                                    voucher["voucher_process_status"] = "Max retries exceeded, please try again."
                                    break                        
                        except requests.exceptions.Timeout as errt:
                            for voucher in processed_voucher_list:
                                if voucher["voucher_id"] == voucher_id:
                                    voucher["voucher_process_status"] = "API server timeout, please try again."
                                    break     
                        except requests.exceptions.RequestException as err:
                            for voucher in processed_voucher_list:
                                if voucher["voucher_id"] == voucher_id:
                                    voucher["voucher_process_status"] = err
                                    break
                    else:
                        for voucher in processed_voucher_list:
                            if voucher["voucher_id"] == voucher_id:
                                voucher["voucher_process_status"] = "Voucher already sold."
                                break
                #build sms string to send
                success_count = sum(1 for voucher in processed_voucher_list if voucher["voucher_process_status"] == "success")   
                success_info = [
                    (voucher["voucher_duration"], voucher["voucher_increment"], voucher["voucher_pin"])
                    for voucher in processed_voucher_list
                    if voucher["voucher_process_status"] == "success"
                ]

        

                return render_template("user_buyvoucher.html", user=current_user, sold_voucher = True, voucherlist=None, processed_voucher_list=processed_voucher_list )             
            else:
                flash("No voucher selected.", category="info")
                return render_template("user_buyvoucher.html",
                                        user=current_user, voucherlist=None, processed_voucher_list=None)
            
        else:
            logout_user()
            flash("Your profile cannot access ths page. You have been logged out.", category="info")
            return redirect(url_for("user_logout.user_logout"))

    if current_loggedin_user.role == "user":

        # get user balance
        api_url = f"{API_URL_BASE}client/{current_loggedin_user.id}"

        user_data = {}
        try:
            # Get user-specific data
            response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
            if response.status_code == 200:
                user_data = response.json()
                if user_data and user_data == {}:
                    flash("user data failed to load.", category="error")
                    return render_template("user_home.user_home", user=current_user)

        except requests.exceptions.HTTPError as errh:
            flash(errh, category="error")
        except requests.exceptions.ConnectionError as errc:
            flash("Max retries exceeded, please try again.", category="error")
        except requests.exceptions.Timeout as errt:
            flash("API server timeout, please try again.", category="error")
        except requests.exceptions.RequestException as err:
            flash(err, category="error")

        if float(user_data.get("balance")) < -1000:
            flash("You balance owing is more than R1000. Please settle before proceeding.", category="error")
            return redirect(url_for("user_home.user_home"))

        if user_data.get("rented_unit") == None:
            flash("You may only purchase on account if your a renting.", category="error")
            return redirect(url_for("user_home.user_home"))
        
        api_url = f"{API_URL_BASE}vouchers/available/grouped"
        try:
            # Get user-specific data
            response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
            if response.status_code == 200:
                voucher_data = response.json()
                if voucher_data and voucher_data != {}:
                 
                    return render_template("user_buyvoucher.html",
                                        user=current_user,
                                        voucherlist=voucher_data)
                else:
                    flash("No Voucher data.", category="error")
                    return render_template("user_buyvoucher.html",
                                        user=current_user, voucherlist=None, processed_voucher_list=voucher_data)
            else:
                flash("No voucher to load.", category="error")

        except requests.exceptions.HTTPError as errh:
            flash(errh, category="error")
        except requests.exceptions.ConnectionError as errc:
            flash("Max retries exceeded, please try again.", category="error")
        except requests.exceptions.Timeout as errt:
            flash("API server timeout, please try again.", category="error")
        except requests.exceptions.RequestException as err:
            flash(err, category="error")
        processed_voucher_list = []
        return render_template("user_buyvoucher.html", user=current_user,voucherlist=None, processed_voucher_list=processed_voucher_list)
    else:
        logout_user()
        flash("Your profile cannot access ths page. You have been logged out.", category="error")
        return redirect(url_for("user_logout.reseller_user"))

# -------------------------------------------
# user VOUCHER History Blueprint (voucher history auth flow)
# -------------------------------------------
user_voucher_history_bp = Blueprint("user_voucherhistory", __name__, template_folder="templates")

@user_voucher_history_bp.route("/voucherhistory", methods=["GET", "POST"])
@login_required
def user_voucher_history():
    current_loggedin_user = session_users.get(str(current_user.id))  # get logged-in user’s ID
    if request.method == "POST":
        print("Post")  # no POST logic yet

    if current_loggedin_user.role != "user":
        logout_user()
        flash("Your profile cannot access ths page. You have been logged out.", category="error")
        return redirect(url_for("user_logout.user_logout"))   
    
    api_url = f"{API_URL_BASE}vouchers/sold/byaccountid/{current_loggedin_user.id}"
    
    try:
        # Get user-specific data
        response = requests.get(api_url, auth=BASIC_AUTH, timeout=5)
        if response.status_code == 200:
            voucher_data = response.json()
            
            if voucher_data and voucher_data.get("total", 0) != 0:
                # Format date
                for voucher in voucher_data.get("vouchers", []):
                    date_sold = voucher.get("date_sold")
                    date_loaded = voucher.get("date_loaded")
                    if date_sold:
                        try:
                            parsed_date = parse_date(date_sold)
                            voucher["date_sold"] = parsed_date.strftime("%d %B %Y %H:%M")
                            parsed_date = parse_date(date_loaded)
                            voucher["date_loaded"] = parsed_date.strftime("%d %B %Y")
                        except (ValueError, TypeError):
                            pass
              
                return render_template("user_voucherhistory.html",
                                       user=current_user,
                                       data=voucher_data)
            else:
                flash("No voucher history.", category="info")
                return render_template("user_voucherhistory.html", user=current_user)
        else:   
            flash("Voucher data failed to load.", category="error")


    except requests.exceptions.HTTPError as errh:
        flash(errh, category="error")
    except requests.exceptions.ConnectionError as errc:
        flash("Max retries exceeded, please try again.", category="error")
    except requests.exceptions.Timeout as errt:
        flash("API server timeout, please try again.", category="error")
    except requests.exceptions.RequestException as err:
        flash(err, category="error")

    return render_template("user_voucherhistory.html", user=current_user)

