from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "12345"

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/users_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# USER TABLE
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))


# GROUP TABLE
class Groups(db.Model):
    __tablename__ = 'group'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    user_id = db.Column(db.Integer)


# CONTACT TABLE
class Contact(db.Model):
    __tablename__ = 'contact'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(15))
    address = db.Column(db.String(200))
    user_id = db.Column(db.Integer)
    group_id = db.Column(db.Integer)


# REGISTER
@app.route('/', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        user = User(name=name, email=email, password=password)
        db.session.add(user)
        db.session.commit()

        return redirect(url_for('login'))

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.name
            return redirect(url_for('dashboard'))

    return render_template('login.html')


@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    uid = session['user_id']

    # User na badha groups
    groups = Groups.query.filter_by(
        user_id=uid
    ).all()

    # Selected group ni ID
    selected_group_id = request.args.get(
        'selected_group_id', type=int
    )

    # Selected group na contacts
    if selected_group_id:
        contacts = Contact.query.filter_by(
            user_id=uid,
            group_id=selected_group_id
        ).all()
    else:
        contacts = Contact.query.filter_by(
            user_id=uid
        ).all()

    return render_template(
        'dashboard.html',
        groups=groups,
        contacts=contacts,
        selected_group_id=selected_group_id
    )

# MANAGE GROUP AND CONTACT
@app.route('/manage', methods=['POST'])
def manage():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    uid = session['user_id']
    action = request.form.get('action')

    # ADD GROUP
    if action == 'add_group':

        group = Groups(
            name=request.form['name'],
            user_id=uid
        )

        db.session.add(group)

    # EDIT GROUP
    elif action == 'edit_group':

        group = Groups.query.filter_by(
            id=request.form['id'],
            user_id=uid
        ).first_or_404()

        group.name = request.form['name']

    # DELETE GROUP
    elif action == 'delete_groups':

        ids = request.form.getlist('group_ids')

        for id in ids:
            group = Groups.query.filter_by(
                id=id, user_id=uid
            ).first()

            if group:
                Contact.query.filter_by(
                    group_id=group.id,
                    user_id=uid
                ).update({'group_id': None})

                db.session.delete(group)

    # ADD CONTACT
    elif action == 'add_contact':

        group_id = request.form.get('group_id') or None

        if group_id:
            group = Groups.query.filter_by(
            id=group_id,
            user_id=uid
        ).first_or_404()

        contact = Contact(
            name=request.form['name'],
            email=request.form['email'],
            phone=request.form['phone'],
            address=request.form['address'],
            user_id=uid,
            group_id=group_id
        )

        db.session.add(contact)
        db.session.commit()

        return redirect(url_for('dashboard',selected_group=group_id ))
    
    # EDIT CONTACT
    elif action == 'edit_contact':

        contact = Contact.query.filter_by(
            id=request.form['id'],
            user_id=uid
        ).first_or_404()

        group_id = request.form.get('group_id') or None

        if group_id:
            Groups.query.filter_by(
                id=group_id,
                user_id=uid
            ).first_or_404()

        contact.name = request.form['name']
        contact.email = request.form['email']
        contact.phone = request.form['phone']
        contact.address = request.form['address']
        contact.group_id = group_id
        db.session.commit()
        
        return redirect(url_for('dashboard',selected_group=group_id ))
    
    # DELETE CONTACT
    elif action == 'delete_contacts':

        ids = request.form.getlist('contact_ids')

        Contact.query.filter(
            Contact.id.in_(ids),
            Contact.user_id == uid
        ).delete(synchronize_session=False)

    db.session.commit()

    return redirect(url_for('dashboard'))

# LOGOUT
@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('login'))


app.run(debug=True)