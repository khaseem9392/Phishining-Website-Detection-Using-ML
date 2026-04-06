import os
from flask import *
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from urllib.parse import urlparse
import ipaddress
import re
from bs4 import BeautifulSoup
import whois
import urllib
import urllib.request
from datetime import datetime
import requests
import os
from sklearn.ensemble import AdaBoostClassifier,StackingClassifier,VotingClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score
from sklearn.model_selection import train_test_split
import mysql.connector


app = Flask(__name__)
app.secret_key = "fghhdfgdfgrthrttgdfsadfsaffgd"

app.config['upload folder'] =r'uploads'
top_doms = pd.read_csv('top-1m.csv', header=None)
from flask import render_template, request
import joblib
import numpy as np

# Load trained RandomForest model
rf_model = joblib.load("RF.joblib")

mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    port="3306",
    database='db'
)

mycursor = mydb.cursor()

def executionquery(query,values):
    mycursor.execute(query,values)
    mydb.commit()
    return

def retrivequery1(query,values):
    mycursor.execute(query,values)
    data = mycursor.fetchall()
    return data

def retrivequery2(query):
    mycursor.execute(query)
    data = mycursor.fetchall()
    return data


@app.route('/')
def home():
    return render_template('index.html')

@app.route('/registration', methods=["GET", "POST"])
def registration():
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        c_password = request.form['conformpassword']
        if password == c_password:
            query = "SELECT UPPER(email) FROM user3"
            email_data = retrivequery2(query)
            email_data_list = []
            for i in email_data:
                email_data_list.append(i[0])
            if email.upper() not in email_data_list:
                query = "INSERT INTO user3 (name, email, password) VALUES (%s, %s, %s)"
                values = (name, email, password)
                executionquery(query, values)
                flash("Registration successful!", "success")
                return render_template('login.html', message="Successfully Registered!")
            return render_template('registration.html', message="This email ID is already exists!")
        return render_template('registration.html', message="Conform password is not match!")
    return render_template('registration.html')


@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']
        
        query = "SELECT UPPER(email) FROM user3"
        email_data = retrivequery2(query)
        email_data_list = []
        for i in email_data:
            email_data_list.append(i[0])
        
        if email.upper() in email_data_list:
            query = "SELECT UPPER(password) FROM user3 WHERE email = %s"
            values = (email,)
            password__data = retrivequery1(query, values)
            if password.upper() == password__data[0][0]:
                global user_email
                user_email = email

                return redirect("/userhome")
            return render_template('login.html', message= "Invalid Password!!")
        return render_template('login.html', message= "This email ID does not exist!")
    return render_template('login.html')

@app.route('/userhome')
def userhome():
    return render_template('userhome.html')

@app.route('/load_data', methods=["POST", "GET"])
def load_data():
    if request.method == "POST":
        file = request.files['file']
        filetype = os.path.splitext(file.filename)[1]
        if filetype == '.csv':
            mypath = os.path.join(app.config['upload folder'], file.filename)
            file.save(mypath)

            # Read CSV with only 500 rows
            df = pd.read_csv(mypath, nrows=500)

            # Convert Index to list
            col_names = df.columns.tolist()
            row_values = df.values.tolist()

            return render_template('load_data.html',
                                   msg='success',
                                   col_name=col_names,
                                   row_val=row_values)
        else:
            return render_template('load_data.html', msg='invalid')

    # Initial page load with no data
    return render_template('load_data.html', msg=None, col_name=None, row_val=None)




@app.route('/model', methods=['GET'])
def model():
    models = [
        "Random Forest", 
        "Decision Tree", 
        "XGBoost", 
        "Gradient Boosting", 
        "Extra Trees"
    ]

    accuracies = [
        0.999871761990254,
        0.9557692307692308,
        0.9429487179487179,
        0.8474358974358974,
        0.9493589743589743
    ]

    # Zip into a list of dicts
    results = [{"name": model, "accuracy": round(acc * 100, 2)} for model, acc in zip(models, accuracies)]

    return render_template('model.html', results=results)


   
@app.route('/prediction', methods=["POST","GET"])
def prediction():
    if request.method == "POST":
        url1 = request.form['a']
        def getDomain(url):
            domain = urlparse(url).netloc
            if re.match(r"^www.", domain):
                domain = domain.replace("www.", "")
            return domain

        def havingIP(url):
            try:
                ipaddress.ip_address(url)
                ip = 1
            except:
                ip = 0
            return ip

        def haveAtSign(url):
            if "@" in url:
                at = 1
            else:
                at = 0
            return at

        def getLength(url):
            if len(url) < 54:
                length = 0
            else:
                length = 1
            return length

        def getDepth(url):
            s = urlparse(url).path.split('/')
            depth = 0
            for j in range(len(s)):
                if len(s[j]) != 0:
                    depth = depth + 1
            return depth

        def redirection(url):
            pos = url.rfind('//')
            if pos > 6:
                if pos > 7:
                    return 1
                else:
                    return 0
            else:
                return 0

        def httpDomain(url):
            domain = urlparse(url).netloc
            if 'https' in domain:
                return 1
            else:
                return 0

        shortening_services = r"bit\.ly|goo\.gl|shorte\.st|go2l\.ink|x\.co|ow\.ly|t\.co|tinyurl|tr\.im|is\.gd|cli\.gs|" \
                              r"yfrog\.com|migre\.me|ff\.im|tiny\.cc|url4\.eu|twit\.ac|su\.pr|twurl\.nl|snipurl\.com|" \
                              r"short\.to|BudURL\.com|ping\.fm|post\.ly|Just\.as|bkite\.com|snipr\.com|fic\.kr|loopt\.us|" \
                              r"doiop\.com|short\.ie|kl\.am|wp\.me|rubyurl\.com|om\.ly|to\.ly|bit\.do|t\.co|lnkd\.in|db\.tt|" \
                              r"qr\.ae|adf\.ly|goo\.gl|bitly\.com|cur\.lv|tinyurl\.com|ow\.ly|bit\.ly|ity\.im|q\.gs|is\.gd|" \
                              r"po\.st|bc\.vc|twitthis\.com|u\.to|j\.mp|buzurl\.com|cutt\.us|u\.bb|yourls\.org|x\.co|" \
                              r"prettylinkpro\.com|scrnch\.me|filoops\.info|vzturl\.com|qr\.net|1url\.com|tweez\.me|v\.gd|" \
                              r"tr\.im|link\.zip\.net"

        def tinyURL(url):
            match = re.search(shortening_services, url)
            if match:
                return 1
            else:
                return 0

        def prefixSuffix(url):
            if '-' in urlparse(url).netloc:
                return 1  # phishing
            else:
                return 0  # legitimate

        # def web_traffic(url):
        #     try:
        #         # Filling the whitespaces in the URL if any
        #         url = urllib.parse.quote(url)
        #         rank = \
        #         BeautifulSoup(urllib.request.urlopen("http://data.alexa.com/data?cli=10&dat=s&url=" + url).read(),
        #                       "xml").find(
        #             "REACH")['RANK']
        #         rank = int(rank)
        #     except TypeError:
        #         return 1
        #     if rank < 100000:
        #         return 1
        #     else:
        #         return 0

        def domainAge(domain_name):
            creation_date = domain_name.creation_date
            expiration_date = domain_name.expiration_date
            if (isinstance(creation_date, str) or isinstance(expiration_date, str)):
                try:
                    creation_date = datetime.strptime(creation_date, '%Y-%m-%d')
                    expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d")
                except:
                    return 1
            if ((expiration_date is None) or (creation_date is None)):
                return 1
            elif ((type(expiration_date) is list) or (type(creation_date) is list)):
                return 1
            else:
                ageofdomain = abs((expiration_date - creation_date).days)
                if ((ageofdomain / 30) < 6):
                    age = 1
                else:
                    age = 0
            return age

        def domainEnd(domain_name):
            expiration_date = domain_name.expiration_date
            if isinstance(expiration_date, str):
                try:
                    expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d")
                except:
                    return 1
            if (expiration_date is None):
                return 1
            elif (type(expiration_date) is list):
                return 1
            else:
                today = datetime.now()
                end = abs((expiration_date - today).days)
                if ((end / 30) < 6):
                    end = 0
                else:
                    end = 1
            return end

        def iframe(response):
            if response == "":
                return 1
            else:
                if re.findall(r"[<iframe>|<frameBorder>]", response.text):
                    return 0
                else:
                    return 1

        def mouseOver(response):
            if response == "":
                return 1
            else:
                if re.findall("<script>.+onmouseover.+</script>", response.text):
                    return 1
                else:
                    return 0

        def rightClick(response):
            if response == "":
                return 1
            else:
                if re.findall(r"event.button ?== ?2", response.text):
                    return 0
                else:
                    return 1

        def forwarding(response):
            if response == "":
                return 1
            else:
                if len(response.history) <= 2:
                    return 0
                else:
                    return 1

        def featureExtraction(url):
            features = []
            # Address bar based features (10)
            features.append(getDomain(url))
            features.append(havingIP(url))
            features.append(haveAtSign(url))
            features.append(getLength(url))
            features.append(getDepth(url))
            features.append(redirection(url))
            features.append(httpDomain(url))
            features.append(tinyURL(url))
            features.append(prefixSuffix(url))

            # Domain based features (4)
            dns = 0
            try:
                domain_name = whois.whois(urlparse(url).netloc)
            except:
                dns = 1

            features.append(dns)
            # features.append(web_traffic(url))
            features.append(1 if dns == 1 else domainAge(domain_name))
            features.append(1 if dns == 1 else domainEnd(domain_name))

            # HTML & Javascript based features (4)
            try:
                response = requests.get(url)
            except:
                response = ""
            features.append(iframe(response))
            features.append(mouseOver(response))
            features.append(rightClick(response))
            features.append(forwarding(response))
            # features.append(label)

            return features

        data0 = pd.read_csv('uploads/url_data_modified.csv')
        data = data0.drop(['Domain','Web_Traffic'], axis=1).copy()
        data = data.sample(frac=1).reset_index(drop=True)
        y = data['Label']
        X = data.drop('Label', axis=1)
        from sklearn.model_selection import train_test_split

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=12)
        from sklearn.ensemble import RandomForestClassifier

        # instantiate the model
        forest = RandomForestClassifier(max_depth=5)

        # fit the model
        forest.fit(X_train, y_train)
        print('aa')
        print(url1)
        print(type(url1))
        my_features = featureExtraction(url1)
        prob_of_doms = top_doms[1].values
        if my_features[0] in prob_of_doms:
            return render_template('prediction.html',msg = 'success')
        else:
            pred1 = forest.predict([my_features[1:]])
            print(pred1)
            if pred1==0:
                msg=""
            else:
                # email=session.get('email')
                # name=session.get('pno')
                # pno=session.get('pno')
                # ts = time.time()
                # date = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d')
                # timeStamp = datetime.datetime.fromtimestamp(ts).strftime('%H:%M:%S')
                # msg = 'The website you are trying to visit not legitimate'
                # t = 'Regards,'
                # t1 = 'Phishing Website.'
                # mail_content = 'Dear ' + name +','+'\n'+msg +'\n' + '\n' + t + '\n' + t1
                # sender_address = ''
                # sender_pass = ''
                # receiver_address = email
                # message = MIMEMultipart()
                # message['From'] = sender_address
                # message['To'] = receiver_address
                # message['Subject'] = 'Phishing Website'
                # message.attach(MIMEText(mail_content, 'plain'))
                # ses = smtplib.SMTP('smtp.gmail.com', 587)
                # ses.starttls()
                # ses.login(sender_address, sender_pass)
                # text = message.as_string()
                # ses.sendmail(sender_address, receiver_address, text)
                # ses.quit()
                # url = "https://www.fast2sms.com/dev/bulkV2"
                
                # message = 'Dear ' + name +','+'\n'+msg
                # no = pno
                # data1 = {
                #     "route": "q",
                #     "message": message,
                #     "language": "english",
                #     "flash": 0,
                #     "numbers": no,
                # }
                
                # headers = {
                #     "authorization": "UwmaiQR5OoA6lSTz93nP0tDxsFEhI7VJrfKkvYjbM2C14Wde8g9lvA2Ghq5VNCjrZ4THWkF1KOwp3Bxd",
                #     "Content-Type": "application/json"
                # }
                
                # response = requests.post(url, headers=headers, json=data1)
                # print(response)
                msg=""
            return render_template('prediction.html',result=pred1,msg = msg)
    return render_template('prediction.html')

import matplotlib.pyplot as plt
import numpy as np
from flask import render_template

@app.route('/graph')
def graph():
    # Models
    models = ["Logistic Regression", "Random Forest", "Decision Tree", "XGBoost"]

    # Example performance metrics (replace with your actual values)
    accuracy = [0.998, 0.999, 0.9985, 0.9991]
    precision = [0.9995, 0.9997, 0.9996, 0.9998]
    recall = [0.9987, 0.9994, 0.9989, 0.9992]
    f1_score = [0.999, 0.9995, 0.9992, 0.9994]

    # Bar width
    bar_width = 0.2
    x = np.arange(len(models))

    # Plot
    plt.figure(figsize=(10, 6))
    plt.bar(x - 1.5*bar_width, accuracy, width=bar_width, label="Accuracy", color="navy")
    plt.bar(x - 0.5*bar_width, precision, width=bar_width, label="Precision", color="orange")
    plt.bar(x + 0.5*bar_width, recall, width=bar_width, label="Recall", color="green")
    plt.bar(x + 1.5*bar_width, f1_score, width=bar_width, label="F1 Score", color="red")

    # Labels and title
    plt.xlabel("Models")
    plt.ylabel("Score")
    plt.title("Model Performance Comparison")
    plt.xticks(x, models)
    plt.ylim(0.990, 1.01)  # Adjust based on your metric scale
    plt.legend(title="Metrics")

    plt.tight_layout()

    # Save plot
    graph_path = "static/assets/img/performance_graph.png"
    plt.savefig(graph_path, format="png")
    plt.close()

    return render_template("graph.html", graph_image=graph_path)






@app.route('/predict_value', methods=['GET', 'POST'])
def predict_value():
    if request.method == 'POST':
        try:
            # Get inputs
            domain = request.form.get("Domain")

            features = [
                int(domain),
                int(request.form.get("Have_At")),
                int(request.form.get("URL_Length")),
                int(request.form.get("URL_Depth")),
                int(request.form.get("Prefix_Suffix")),
                int(request.form.get("Web_Traffic")),
                int(request.form.get("Domain_Age")),
                int(request.form.get("Right_Click")),
            ]

            input_data = np.array(features).reshape(1, -1)
            prediction = rf_model.predict(input_data)[0]

            # Map prediction result (no "encoded" word)
            result = (
                f"Prediction → Legitimate Website ✅"
                if prediction == 1
                else f"Prediction → Phishing Website ❌"
            )

            return render_template("predict_value.html", result=result)

        except Exception as e:
            return render_template("predict_value.html", result=f"Error: {str(e)}")

    return render_template("predict_value.html")


if __name__ == '__main__':
    app.run(debug=True)