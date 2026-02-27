from flask import Flask, render_template, redirect, url_for, flash, request
from config import Config
from models import db, User, Post, Comment, Notification, followers
from forms import RegisterForm, LoginForm, PostForm, CommentForm, EditProfileForm
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- HOME ----------------
@app.route('/')
@login_required
def home():

    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'newest')

    followed_posts = Post.query\
        .join(followers, (followers.c.followed_id == Post.user_id))\
        .filter(followers.c.follower_id == current_user.id)

    own_posts = Post.query.filter_by(user_id=current_user.id)

    posts_query = followed_posts.union(own_posts)

    if sort == 'oldest':
        posts_query = posts_query.order_by(Post.created_at.asc())
    elif sort == 'liked':
        posts_query = posts_query\
            .outerjoin(Post.liked_by)\
            .group_by(Post.id)\
            .order_by(db.func.count().desc())
    else:
        posts_query = posts_query.order_by(Post.created_at.desc())

    posts = posts_query.paginate(page=page, per_page=5)

    form = CommentForm()

    return render_template(
        'home.html',
        posts=posts.items,
        pagination=posts,
        form=form,
        sort=sort
    )
# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():

    form = RegisterForm()

    if form.validate_on_submit():

        existing_user = User.query.filter_by(email=form.email.data).first()

        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(form.password.data)

        user = User(
            email=form.email.data,
            nickname=form.nickname.data,
            password=hashed_password
        )

        db.session.add(user)
        db.session.commit()

        flash("Account created!")
        return redirect(url_for('login'))

    return render_template('register.html', form=form)


# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():

    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash("Login failed")

    return render_template('login.html', form=form)


# ---------------- LOGOUT ----------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ---------------- CREATE POST ----------------
@app.route('/create_post', methods=['GET', 'POST'])
@login_required
def create_post():

    form = PostForm()

    if form.validate_on_submit():

        image_file = None

        if form.image.data:
            filename = secure_filename(form.image.data.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            form.image.data.save(image_path)
            image_file = filename

        post = Post(
            content=form.content.data,
            image=image_file,
            author=current_user
        )

        db.session.add(post)
        db.session.commit()

        flash("Post created!")
        return redirect(url_for('home'))

    return render_template('create_post.html', form=form)


# ---------------- COMMENT ----------------
@app.route('/comment/<int:post_id>', methods=['POST'])
@login_required
def add_comment(post_id):

    form = CommentForm()
    post = Post.query.get_or_404(post_id)

    if form.validate_on_submit():

        comment = Comment(
            text=form.text.data,
            user=current_user,
            post_id=post_id
        )

        db.session.add(comment)

        if post.author != current_user:
            notification = Notification(
                message=f"{current_user.nickname} commented on your post",
                user=post.author
            )
            db.session.add(notification)

        db.session.commit()

    return redirect(url_for('home'))


# ---------------- DELETE POST ----------------
@app.route('/delete_post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):

    post = Post.query.get_or_404(post_id)

    if post.author != current_user and current_user.id != 1:
        flash("You cannot delete this post.")
        return redirect(url_for('home'))

    # 🔥 Delete image file if exists
    if post.image:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], post.image)
        if os.path.exists(image_path):
            os.remove(image_path)

    db.session.delete(post)
    db.session.commit()

    flash("Post deleted.")
    return redirect(url_for('home'))


# ---------------- DELETE COMMENT ----------------
@app.route('/delete_comment/<int:comment_id>', methods=['POST'])
@login_required
def delete_comment(comment_id):

    comment = Comment.query.get_or_404(comment_id)

    if comment.user != current_user and current_user.id != 1:
        flash("You cannot delete this comment.")
        return redirect(url_for('home'))

    db.session.delete(comment)
    db.session.commit()

    flash("Comment deleted.")
    return redirect(url_for('home'))


# ---------------- PROFILE ----------------
@app.route('/profile/<int:user_id>')
@login_required
def profile(user_id):

    user = User.query.get_or_404(user_id)
    posts = Post.query.filter_by(user_id=user.id)\
        .order_by(Post.created_at.desc()).all()

    return render_template('profile.html', user=user, posts=posts)


# ---------------- EDIT PROFILE ----------------
@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():

    form = EditProfileForm()

    if form.validate_on_submit():

        current_user.nickname = form.nickname.data
        current_user.bio = form.bio.data

        if form.profile_image.data:

            # 🔥 Delete old image except default
            if current_user.profile_image != "default.png":
                old_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    current_user.profile_image
                )
                if os.path.exists(old_path):
                    os.remove(old_path)

            filename = secure_filename(form.profile_image.data.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            form.profile_image.data.save(image_path)

            current_user.profile_image = filename

        db.session.commit()

        flash("Profile updated successfully!")
        return redirect(url_for('profile', user_id=current_user.id))

    elif request.method == 'GET':
        form.nickname.data = current_user.nickname
        form.bio.data = current_user.bio

    return render_template('edit_profile.html', form=form)
# ---------------- EDIT POST ----------------
@app.route('/edit_post/<int:post_id>', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):

    post = Post.query.get_or_404(post_id)

    # Permission check
    if post.author != current_user and current_user.id != 1:
        flash("You cannot edit this post.")
        return redirect(url_for('home'))

    form = PostForm()

    if form.validate_on_submit():

        post.content = form.content.data

        if form.image.data:

            # 🔥 Delete old image if exists
            if post.image:
                old_path = os.path.join(app.config['UPLOAD_FOLDER'], post.image)
                if os.path.exists(old_path):
                    os.remove(old_path)

            filename = secure_filename(form.image.data.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            form.image.data.save(image_path)

            post.image = filename

        db.session.commit()

        flash("Post updated successfully!")
        return redirect(url_for('home'))

    elif request.method == 'GET':
        form.content.data = post.content

    return render_template('edit_post.html', form=form)

# ---------------- EDIT COMMENT ----------------
@app.route('/edit_comment/<int:comment_id>', methods=['GET', 'POST'])
@login_required
def edit_comment(comment_id):

    comment = Comment.query.get_or_404(comment_id)

    if comment.user != current_user and current_user.id != 1:
        flash("You cannot edit this comment.")
        return redirect(url_for('home'))

    form = CommentForm()

    if form.validate_on_submit():
        comment.text = form.text.data
        db.session.commit()

        flash("Comment updated.")
        return redirect(url_for('home'))

    elif request.method == 'GET':
        form.text.data = comment.text

    return render_template('edit_comment.html', form=form)


# ---------------- LIKE POST ----------------
@app.route('/like_post/<int:post_id>', methods=['POST'])
@login_required
def like_post(post_id):

    post = Post.query.get_or_404(post_id)

    liked = False

    if post in current_user.liked_posts:
        current_user.liked_posts.remove(post)
    else:
        current_user.liked_posts.append(post)
        liked = True

        if post.author != current_user:
            notification = Notification(
                message=f"{current_user.nickname} liked your post",
                user=post.author
            )
            db.session.add(notification)

    db.session.commit()

    return {
        "liked": liked,
        "count": post.liked_by.count()
    }


# ---------------- FOLLOW ----------------
@app.route('/follow/<int:user_id>', methods=['POST'])
@login_required
def follow(user_id):

    user = User.query.get_or_404(user_id)

    following = False

    if user != current_user:

        if current_user.followed.filter_by(id=user.id).first():
            current_user.followed.remove(user)
        else:
            current_user.followed.append(user)
            following = True

            notification = Notification(
                message=f"{current_user.nickname} followed you",
                user=user
            )
            db.session.add(notification)

        db.session.commit()

    return {
        "following": following,
        "followers_count": user.followers.count()
    }

# ---------------- NOTIFICATIONS ----------------
@app.route('/notifications')
@login_required
def notifications():

    notes = Notification.query\
    .filter_by(user_id=current_user.id)\
    .order_by(Notification.timestamp.desc()).all()

    # Mark all as read
    for note in notes:
        note.is_read = True

    db.session.commit()

    return render_template('notifications.html', notes=notes)


# ---------------- RUN APP ----------------
@app.route('/search')
@login_required
def search():

    query = request.args.get('q')
    users = []

    if query:
        users = User.query.filter(
            User.nickname.ilike(f"%{query}%")
        ).all()

    return render_template('search.html', users=users, query=query)

@app.route('/unread_count')
@login_required
def unread_count():

    count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()

    return {"count": count}
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

