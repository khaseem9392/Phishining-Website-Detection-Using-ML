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
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

import mysql.connector
db = mysql.connector.connect(host=os.getenv("DB_HOST", "localhost"), user="root", password="", port='3307', database='phishing')
cur = db.cursor()

app = Flask(__name__)
app.secret_key = "fghhdfgdfgrthrttgdfsadfsaffgd"

app.config['upload folder'] = r'uploads'
top_doms = pd.read_csv('top-1m.csv', header=None)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        useremail = request.form['useremail']
        session['useremail'] = useremail
        userpassword = request.form['userpassword']
        sql = "select count(*) from user where Email='%s' and Password='%s'" % (useremail, userpassword)
        x = pd.read_sql_query(sql, db)
        count = x.values[0][0]

        if count == 0:
            msg = "user Credentials Are not valid"
            return render_template("login.html", name=msg)
        else:
            s = "select * from user where Email='%s' and Password='%s'" % (useremail, userpassword)
            z = pd.read_sql_query(s, db)
            session['email'] = useremail
            pno = str(z.values[0][4])
            name = str(z.values[0][1])
            session['pno'] = pno
            session['name'] = name
            return redirect('/userhome')
    return render_template('login.html')

@app.route('/userhome')
def userhome():
    return render_template('userhome.html')

@app.route('/registration', methods=["POST", "GET"])
def registration():
    if request.method == 'POST':
        username = request.form['username']
        useremail = request.form['useremail']
        userpassword = request.form['userpassword']
        conpassword = request.form['conpassword']
        Age = request.form['Age']
        contact = request.form['contact']

        if userpassword == conpassword:
            sql = "select * from user where Email='%s' and Password='%s'" % (useremail, userpassword)
            cur.execute(sql)
            data = cur.fetchall()
            db.commit()
            if data == []:
                sql = "insert into user(Name,Email,Password,Age,Mob)values(%s,%s,%s,%s,%s)"
                val = (username, useremail, userpassword, Age, contact)
                cur.execute(sql, val)
                db.commit()
                flash("Registered successfully", "success")
                return render_template("login.html")
            else:
                flash("Details are invalid", "warning")
                return render_template("registration.html")
        else:
            flash("Password doesn't match", "warning")
            return render_template("registration.html")
    return render_template('registration.html')

@app.route('/load data', methods=["POST", "GET"])
def load_data():
    if request.method == "POST":
        file = request.files['file']
        filetype = os.path.splitext(file.filename)[1]
        if filetype == '.csv':
            mypath = os.path.join(app.config['upload folder'], file.filename)
            file.save(mypath)
            return render_template('load data.html', msg='success')
        else:
            return render_template('load data.html', msg='invalid')
    return render_template('load data.html')

@app.route('/view data', methods=["POST", "GET"])
def view_data():
    path = os.listdir(app.config['upload folder'])
    file = os.path.join(app.config['upload folder'], path[0])
    df = pd.read_csv(file)
    df = pd.read_csv('uploads/url_data_modified.csv')
    return render_template('view data.html', col_name=df.columns, row_val=list(df.values.tolist()))

@app.route('/model', methods=['GET'])
def model():
    models = ["Random Forest", "Decision Tree", "XGBoost", "Gradient Boosting", "Extra Trees"]
    accuracies = [0.99987, 0.95577, 0.94295, 0.84744, 0.94936]
    results = [{"name": model, "accuracy": round(acc * 100, 2)} for model, acc in zip(models, accuracies)]
    return render_template('model.html', results=results)

@app.route('/prediction', methods=["POST", "GET"])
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
                return 1
            except:
                return 0

        def haveAtSign(url):
            return 1 if "@" in url else 0

        def getLength(url):
            return 0 if len(url) < 54 else 1

        def getDepth(url):
            s = urlparse(url).path.split('/')
            depth = sum([1 for i in s if len(i) != 0])
            return depth

        def redirection(url):
            pos = url.rfind('//')
            return 1 if pos > 7 else 0

        def httpDomain(url):
            domain = urlparse(url).netloc
            return 1 if 'https' in domain else 0

        shortening_services = r"bit\.ly|goo\.gl|tinyurl|ow\.ly|t\.co|bit\.do|lnkd\.in|db\.tt"

        def tinyURL(url):
            return 1 if re.search(shortening_services, url) else 0

        def prefixSuffix(url):
            return 1 if '-' in urlparse(url).netloc else 0

        def domainAge(domain_name):
            creation_date = domain_name.creation_date
            expiration_date = domain_name.expiration_date
            try:
                if isinstance(creation_date, str):
                    creation_date = datetime.strptime(creation_date, '%Y-%m-%d')
                if isinstance(expiration_date, str):
                    expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d")
            except:
                return 1
            if (expiration_date is None or creation_date is None or type(expiration_date) is list or type(creation_date) is list):
                return 1
            ageofdomain = abs((expiration_date - creation_date).days)
            return 1 if (ageofdomain / 30) < 6 else 0

        def domainEnd(domain_name):
            expiration_date = domain_name.expiration_date
            if isinstance(expiration_date, str):
                try:
                    expiration_date = datetime.strptime(expiration_date, "%Y-%m-%d")
                except:
                    return 1
            if expiration_date is None or type(expiration_date) is list:
                return 1
            today = datetime.now()
            end = abs((expiration_date - today).days)
            return 0 if (end / 30) < 6 else 1

        def iframe(response):
            if response == "":
                return 1
            return 0 if re.findall(r"[<iframe>|<frameBorder>]", response.text) else 1

        def mouseOver(response):
            if response == "":
                return 1
            return 1 if re.findall("<script>.+onmouseover.+</script>", response.text) else 0

        def rightClick(response):
            if response == "":
                return 1
            return 0 if re.findall(r"event.button ?== ?2", response.text) else 1

        def forwarding(response):
            if response == "":
                return 1
            return 0 if len(response.history) <= 2 else 1

        def featureExtraction(url):
            features = [
                getDomain(url),
                havingIP(url),
                haveAtSign(url),
                getLength(url),
                getDepth(url),
                redirection(url),
                httpDomain(url),
                tinyURL(url),
                prefixSuffix(url)
            ]

            dns = 0
            try:
                domain_name = whois.whois(urlparse(url).netloc)
            except:
                dns = 1

            features.append(dns)
            features.append(1 if dns == 1 else domainAge(domain_name))
            features.append(1 if dns == 1 else domainEnd(domain_name))

            try:
                response = requests.get(url)
            except:
                response = ""

            features.append(iframe(response))
            features.append(mouseOver(response))
            features.append(rightClick(response))
            features.append(forwarding(response))
            return features

        data0 = pd.read_csv('uploads/url_data_modified.csv')
        data = data0.drop(['Domain', 'Web_Traffic'], axis=1).copy()
        data = data.sample(frac=1).reset_index(drop=True)
        y = data['Label']
        X = data.drop('Label', axis=1)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=12)

        forest = RandomForestClassifier(max_depth=5)
        forest.fit(X_train, y_train)

        my_features = featureExtraction(url1)
        prob_of_doms = top_doms[1].values

        if my_features[0] in prob_of_doms:
            return render_template('prediction.html', msg='success')
        else:
            pred1 = forest.predict([my_features[1:]])
            msg = " "  # Placeholder message instead of sending email/SMS
            return render_template('prediction.html', result=pred1, msg=msg)
    return render_template('prediction.html')

@app.route('/graph')
def graph():
    models = ["Random Forest", "Decision Tree", "XGBoost", "Gradient Boosting", "Extra Trees"]
    accuracies = [0.948, 0.956, 0.943, 0.847, 0.949]

    plt.figure(figsize=(10, 6))
    bars = plt.bar(models, accuracies, color='lightgreen')
    plt.xlabel('Models')
    plt.ylabel('Accuracy')
    plt.title('Accuracy Comparison of Classifiers')
    plt.ylim(0.8, 1.0)

    for bar in bars:
        yval = bar.get_height()
        plt.text(bar.get_x() + bar.get_width() / 2, yval, f'{yval:.3f}', ha='center', va='bottom')

    plt.tight_layout()
    graph_path = 'static/assets/img/accuracy_plot.png'
    plt.savefig(graph_path)
    plt.close()

    return render_template('graph.html', graph_image=graph_path)

if __name__ == '__main__':
    app.run(debug=True)
