# Honey Game - Manuel-utilisation
---

## Lien vers le Jeu
Dans un terminal :

Tout d'abord installe la version python si ce n'est pas déjà fait via la commande : 'pip install python'

active un evironnement virtuel via les commandes:
'python -m venv nom_enviroment virtuel';
'.nom_environnement\Scripts\activate';

puis install le framework Flask via la commande :
'pip install flask'; et 
'pip install flask-socketiO'; pour le jeu multijoueur temps réel 
'pip install numpy', utilise la loi normale centrer au tour 15 ET ECART-type 4 pour plus de variabilité de la commandes IA.

puis déplacer vous vers le dossier ou se trouve le fichier app.py(l'application)
avec la commande : 'cd nom_dossier';

Une fois dans ce dossier : tape 'python app.py' ou 'flask run'
et cliquer sur le lien suivant : http://127.0.0.1:5000

--------
## Introduction
Le **Honey Game** est un jeu de simulation qui illustre les défis de la gestion de la chaîne d'approvisionnement. Les joueurs incarnent différents rôles dans une chaîne d'approvisionnement (Détaillant, Grossiste, Distributeur, Usine) et doivent collaborer pour minimiser les coûts tout en répondant à la demande du client final.

---

## Objectif du Jeu
L'objectif principal est de minimiser le **coût total de la chaîne d'approvisionnement**, qui inclut :
- Les coûts de stockage (unités excédentaires en stock).
- Les coûts de rupture (unités non disponibles pour répondre à la demande).

---

## Rôles dans le Jeu
1. **Détaillant (Retailer)** : Reçoit les commandes des clients finaux et passe des commandes au Grossiste.
2. **Grossiste (Wholesaler)** : Fournit le Détaillant et passe des commandes au Distributeur.
3. **Distributeur (Distributor)** : Fournit le Grossiste et passe des commandes à l'Usine.
4. **Usine (Factory)** : Produit les biens et les expédie au Distributeur.

Chaque rôle est responsable de gérer son stock et de passer des commandes pour répondre à la demande.

---

## Règles du Jeu
1. **Demandes des Clients** : Chaque semaine, le Détaillant reçoit une demande du client final. Cette demande est inconnue à l'avance.
2. **Délais** :
   - Les commandes mettent un certain nombre de semaines à être livrées.
   - Les produits commandés mettent également du temps à arriver.
3. **Coûts** :
   - **Coût de stockage** : Chaque unité en stock coûte un montant fixe par semaine.
   - **Coût de rupture** : Chaque unité manquante pour répondre à la demande coûte un montant plus élevé.
4. **Communication Limitée** : Les joueurs ne peuvent pas communiquer directement entre eux. Ils ne connaissent que les commandes qu'ils reçoivent et les expéditions qu'ils envoient.

---

## Comment Jouer
### Étape 1 : Configuration
1. Lancez l'application et accédez à la page d'accueil.
2. Configurez les paramètres du jeu :
   - Nombre de semaines.
   - IA ou Multijoueur 
3. Démarrez une nouvelle partie.

### Étape 2 : Jouer une Semaine
1. **Recevoir la Demande** :
   - Chaque rôle reçoit une demande (du client final ou du rôle suivant dans la chaîne).
2. **Expédier les Produits** :
   - Expédiez les produits disponibles pour répondre à la demande.
3. **Passer une Commande** :
   - Passez une commande au rôle précédent dans la chaîne pour reconstituer votre stock.
4. **Mise à Jour des Stocks** :
   - Les stocks sont mis à jour en fonction des expéditions et des livraisons reçues.

### Étape 3 : Répéter
Répétez les étapes ci-dessus pour chaque semaine jusqu'à la fin du jeu.

---

## Conseils pour Réussir
1. **Évitez les Surstocks** : Commandez uniquement ce qui est nécessaire pour éviter des coûts de stockage élevés.
2. **Anticipez les Délais** : Prenez en compte les délais de livraison pour éviter les ruptures.
3. **Analysez les Tendances** : Essayez de prédire la demande future en fonction des données disponibles.
4. **Collaborez Indirectement** : Bien que la communication directe soit interdite, essayez de comprendre les besoins des autres rôles à travers leurs commandes.

---

## Analyse des Résultats
À la fin du jeu, vous pourrez consulter :
- Les coûts cumulés par rôle.
- Les graphiques des stocks, des commandes et des coûts.
- Une interprétation des résultats avec des suggestions d'amélioration.

---

## Technologies Utilisées
- **Frontend** : HTML, CSS, JavaScript (Chart.js pour les graphiques).
- **Backend** : Flask (Python).

