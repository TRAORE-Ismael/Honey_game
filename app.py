from flask import Flask, render_template, request, redirect, url_for, session, flash
import random
import string # Import string for game ID generation
import datetime # Import datetime
from game_logic import Game, ROLES # Import from game_logic
from flask_socketio import SocketIO, emit, join_room # Import join_room

app = Flask(__name__)
app.config.from_pyfile('config.py')
socketio = SocketIO(app)

# Stockage en mémoire des parties
GAMES = {} # Stockage des parties en cours
USERS = {} # Stockage simple des utilisateurs {username: password} - NON SÉCURISÉ

# Game logic is now in game_logic.py

# --------- Context Processors ---------
@app.context_processor
def inject_now():
    return {'current_time': datetime.datetime.utcnow()}

# --------- Routes ---------

@app.route('/accueil')
def accueil():
    # Si l'utilisateur est déjà connecté, le rediriger vers la page principale du jeu
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('accueil.html')

@app.route('/')
def home():
    # La racine redirige vers l'accueil
    return redirect(url_for('accueil'))

@app.route('/index') # Ancienne page d'accueil, devient la page post-connexion
def index():
    # Protéger cette page : rediriger vers l'accueil si non connecté
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour accéder à cette page.", "login_error")
        return redirect(url_for('accueil'))
    # Si connecté, afficher la page de choix créer/rejoindre
    return render_template('index.html') # Assurez-vous que index.html existe et contient les liens vers créer/rejoindre

@app.route('/join_create/<action>', methods=['GET','POST'])
def join_create(action):
    # This route is now deprecated, keeping for potential backward compatibility or future use
    # Redirecting to new routes
    if action == 'create':
        return redirect(url_for('create_game'))
    elif action == 'join':
         return redirect(url_for('join_game'))
    else:
        return redirect(url_for('index'))

@socketio.on('connect')
def test_connect():
    session['player_id'] = request.sid
    print(f"Client connected: {request.sid}")
    # Join room if game_id is already in session (player is rejoining/refreshing game page)
    gid = session.get('game_id')
    if gid and gid in GAMES:
        join_room(gid)
        print(f"Socket {request.sid} joined room {gid}")
    emit('my response', {'data': 'Connected!'}) # Send confirmation to client

@socketio.on('disconnect')
def test_disconnect():
    # Here you might want to handle player leaving, e.g., remove from game.players
    print(f"Client disconnected: {request.sid}")

@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username')
    password = request.form.get('password')

    if not username or not password:
        flash("Nom d'utilisateur et mot de passe requis.", "register_error")
        return redirect(url_for('accueil'))

    if username in USERS:
        flash("Ce nom d'utilisateur existe déjà.", "register_error")
        return redirect(url_for('accueil'))

    # Enregistrer l'utilisateur (en clair - PAS SÉCURISÉ)
    # Pour une vraie application, il faudrait hasher le mot de passe
    USERS[username] = password
    print(f"Utilisateur enregistré: {username}") # Log serveur
    flash("Inscription réussie ! Vous pouvez maintenant vous connecter.", "login_success") # Message pour la modale de connexion
    return redirect(url_for('accueil'))

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')

    if not username or not password:
        flash("Nom d'utilisateur et mot de passe requis.", "login_error")
        return redirect(url_for('accueil'))

    # Vérifier l'utilisateur et le mot de passe (comparaison simple - PAS SÉCURISÉ)
    if username not in USERS or USERS[username] != password:
        flash("Nom d'utilisateur ou mot de passe incorrect.", "login_error")
        return redirect(url_for('accueil'))

    # Connexion réussie
    session['user_id'] = username # Stocker l'utilisateur dans la session
    print(f"Utilisateur connecté: {username}") # Log serveur
    return redirect(url_for('index')) # Rediriger vers la page principale du jeu

@app.route('/logout')
def logout():
    session.pop('user_id', None) # Retirer l'utilisateur de la session
    flash("Vous avez été déconnecté.", "info")
    return redirect(url_for('accueil'))

@app.route('/about')
def about():
    # Créer une page about.html simple
    return render_template('about.html') # Assurez-vous de créer ce fichier

@app.route('/contact')
def contact():
    # Créer une page contact.html simple
    return render_template('contact.html') # Assurez-vous de créer ce fichier


@app.route('/create_game', methods=['GET', 'POST'])
def create_game():
    if request.method == 'POST':
        try:
            duration = int(request.form['duration'])
            if duration <= 0:
                raise ValueError("Duration must be positive")
        except ValueError:
            return render_template('create_game.html', error="Durée invalide.")

        ai_roles = request.form.getlist('ai_roles')
        if len(ai_roles) > 3:
            return render_template('create_game.html', error="Vous ne pouvez sélectionner que 3 rôles maximum pour l'IA.")

        # Generate unique game ID
        while True:
            gid = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if gid not in GAMES:
                break

        game = Game(
            duration=duration,
            initial_demand=app.config.get('INITIAL_DEMAND', 4),
            price_per_unit=app.config.get('PRICE_PER_UNIT', 5),
            target_stock=app.config.get('TARGET_STOCK', 12),
            transport_delay=app.config.get('TRANSPORT_DELAY', 1),
            production_delay=app.config.get('PRODUCTION_DELAY', 2),
            holding_cost_per_unit=app.config.get('HOLDING_COST_PER_UNIT', 5),
            backlog_cost_per_unit=app.config.get('BACKLOG_COST_PER_UNIT', 8),
            players={}
        )

        # Assign AI roles
        for role in ai_roles:
            if role in game.roles:
                game.roles[role]['assigned'] = True
                game.roles[role]['is_human'] = False # Explicitly set AI as not human
                game.roles[role]['nickname'] = 'IA' # Assign default nickname for AI

        GAMES[gid] = game
        session['game_id'] = gid # Store game ID for the creator

        available_roles = [r for r in ROLES if not game.roles[r]['assigned']] # Check assigned flag

        # Redirect to choose role page for the creator
        return render_template('choose_creator_role.html', game_id=gid, available_roles=available_roles)

    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour créer une partie.", "login_error")
        return redirect(url_for('accueil'))
    return render_template('create_game.html')

@app.route('/join_game')
def join_game():
    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour rejoindre une partie.", "login_error")
        return redirect(url_for('accueil'))
    return render_template('join_game.html')

@app.route('/choose_role', methods=['POST'])
def choose_role():
    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour choisir un rôle.", "login_error")
        return redirect(url_for('accueil'))
    gid = request.form['game_id']
    if gid not in GAMES:
        return render_template('index.html', error="La partie n'existe pas.")
    game = GAMES[gid]
    # Determine available roles (roles not assigned to AI or human)
    available_roles = [r for r in ROLES if not game.roles[r]['assigned']]
    return render_template('choose_role.html', game_id=gid, available_roles=available_roles)

@app.route('/join', methods=['POST'])
def join():
    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour rejoindre la partie.", "login_error")
        return redirect(url_for('accueil'))
    gid = request.form['game_id']
    nickname = request.form['nickname']
    role = request.form['role']
    if gid not in GAMES:
        # Handle error: game doesn't exist
        return render_template('index.html', error="La partie n'existe pas.")
    game = GAMES[gid]
    # Check if role is valid and not already assigned
    if role not in ROLES or game.roles[role]['assigned']:
        # Handle error: role already taken or invalid
        available_roles = [r for r in ROLES if not game.roles[r]['assigned']]
        # Determine if the request came from creator or joiner page to render correct template
        # This distinction might be complex; for now, redirecting to index on error might be simpler
        # Or always render choose_role with an error
        return render_template('choose_role.html', game_id=gid, available_roles=available_roles, error="Ce rôle n'est pas disponible.")

    session['game_id'] = gid
    session['role'] = role
    session['nickname'] = nickname
    game.roles[role]['nickname'] = nickname
    game.roles[role]['assigned'] = True
    game.roles[role]['is_human'] = True # Mark role as assigned to a human
    # Potentially add player to game.players dictionary here if needed

    # Add player to the SocketIO room for this game
    player_sid = session.get('player_id') # Get SID stored on connect
    if player_sid:
        join_room(gid, sid=player_sid)
        print(f"Socket {player_sid} joined room {gid} via /join route")
    else:
        # This case might happen if the connect event didn't fire properly before /join
        # Or if session handling is inconsistent. Might need more robust handling.
        print(f"Warning: Could not find player_id in session for game {gid} during /join")

    return redirect(url_for('game'))

@app.route('/game')
def game():
    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour accéder à la partie.", "login_error")
        return redirect(url_for('accueil'))
    gid  = session.get('game_id')
    role = session.get('role')
    if not gid or not role or gid not in GAMES:
        return redirect(url_for('index'))
    game = GAMES[gid]
    # Check if game ended *before* this request
    if game.current_week > game.duration:
        return redirect(url_for('results'))
    # Get full game state for initial render
    initial_game_state = game.get_game_state()
    game_history = game.get_history()
    # Pass the current player's role separately for convenience in template logic
    current_player_role = role
    return render_template('game.html', initial_game_state=initial_game_state, game_history=game_history, current_player_role=current_player_role)

@app.route('/place_order', methods=['POST'])
def place_order():
    # Protéger cette route
    if 'user_id' not in session:
        # Retourner une erreur claire si non connecté, car c'est une requête POST
        # On ne peut pas simplement rediriger ici sans perdre la soumission
        # Idéalement, le bouton ne devrait pas être actif si non connecté,
        # mais ajoutons une sécurité serveur.
        # Pour l'instant, on redirige, mais ce n'est pas idéal pour une API POST.
        flash("Session expirée ou non connecté. Veuillez vous reconnecter.", "login_error")
        return redirect(url_for('accueil')) # Redirection simple pour l'instant
    gid   = session.get('game_id')
    role  = session.get('role')
    if not gid or not role or gid not in GAMES: # Check session validity early
        return redirect(url_for('index'))
    try:
        # Tentative d'accès à la clé 'order' et conversion en entier
        order_str = request.form['order'] # Accéder d'abord comme chaîne
        if not order_str: # Vérifier si la chaîne est vide
             raise ValueError("Order value cannot be empty")
        order = int(order_str)
        if order < 0:
            raise ValueError("Order cannot be negative")
    except KeyError:
        # Gérer le cas où la clé 'order' est absente de la requête
        game = GAMES[gid]
        initial_game_state = game.get_game_state()
        game_history = game.get_history()
        initial_game_state['roles'][role]['error'] = "Erreur: Donnée de commande manquante."
        return render_template('game.html', initial_game_state=initial_game_state, game_history=game_history, current_player_role=role), 400 # Renvoyer 400 explicitement
    except ValueError:
        # Gérer le cas où la valeur n'est pas un entier valide ou est négative
        # Re-render game page with an error message, include history
        game = GAMES[gid]
        # Need full state for re-render
        initial_game_state = game.get_game_state()
        game_history = game.get_history()
        initial_game_state['roles'][role]['error'] = "Commande invalide." # Add error to specific role data
        return render_template('game.html', initial_game_state=initial_game_state, game_history=game_history, current_player_role=role)

    game = GAMES[gid]
    player_id = session.get('player_id') # Keep player_id if needed by game logic later

    # Call the new function to register the order
    # This function will internally check if all humans have ordered and then run _process_full_week if needed.
    # It returns the *current* game state, reflecting whether the week advanced or is waiting.
    game_state = game.register_player_order(player_role=role, order_value=order, player_id=player_id)

    # Always emit the updated game state to everyone in the room
    # This ensures UIs update even if the week didn't advance (e.g., to show who has ordered)
    socketio.emit('game_update', game_state, room=gid)
    # Check if game just ended
    if game.current_week > game.duration:
        return redirect(url_for('results'))
    # Game continues, render game page (or redirect to prevent form resubmission)
    # Redirecting is generally better after POST
    return redirect(url_for('game'))
    # data = game.get_role_data(role)
    # game_history = game.get_history()
    # return render_template('game.html', game_data=data, game_history=game_history)

@app.route('/results')
def results():
    # Protéger cette route
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour voir les résultats.", "login_error")
        return redirect(url_for('accueil'))
    gid = session.get('game_id')
    if not gid or gid not in GAMES:
        return redirect(url_for('index'))
    game = GAMES[gid]
    # Ensure game is actually finished before showing results
    if game.current_week <= game.duration:
        # Maybe redirect back to game? Or show an error?
        # For now, redirect to game if not finished.
        return redirect(url_for('game'))

    history = game.get_history()
    # Pass ROLES and history to template. Costs are in history.
    return render_template('results.html', history=history, roles=ROLES)

if __name__ == '__main__':
    # Debug mode is controlled by config.py and environment variables
    socketio.run(app, debug=app.config.get('DEBUG', False))
