import random
import numpy as np

# Chaîne : retailer ← wholesaler ← distributor ← factory
ROLES = ['retailer', 'wholesaler', 'distributor', 'factory']

class Game:
    def __init__(self, duration, initial_demand, price_per_unit, target_stock,
                 transport_delay, production_delay, holding_cost_per_unit, backlog_cost_per_unit, players=None):
        # Stockage des paramètres
        self.initial_demand = initial_demand
        self.price_per_unit = price_per_unit
        self.target_stock = target_stock
        self.transport_delay = transport_delay
        self.production_delay = production_delay
        self.holding_cost_per_unit = holding_cost_per_unit
        self.backlog_cost_per_unit = backlog_cost_per_unit
        self.duration = duration
        # La simulation démarre à la semaine 1 (la semaine 0 sera l'état initial)
        self.current_week = 1
        self.history = []  # Historique incluant l'état initial
        self.players = players if players is not None else {}
        self.pending_orders = {}  # Commandes en attente pour la semaine en cours

        # Initialisation de l'état pour chaque rôle
        self.roles = {
            r: {
                'inventory': target_stock,     # Stock initial
                'backlog': 0,                  # Backlog initial
                'current_cost': 0,             # Coût cumulé
                'week_cost': 0,                # Coût de la semaine en cours
                'order_placed': 5,             # Décision de commande pour la semaine 1 (valeur initiale)
                # 'order_placed_last': 5,      # SUPPRIMÉ - Introduisait un délai non souhaité
                'last_order': 5,               # Demande reçue initialement (base pour décision IA semaine 1)
                'last_outgoing': 5,            # Expédition initiale
                'nickname': '',
                'assigned': False,
                'is_human': False,
                'has_ordered_this_turn': False
            } for r in ROLES
        }

        # Initialisation des pipelines
        # Pour les rôles non-factory, 5 unités arrivent aux semaines 1 et 2
        self.deliveries = {r: {1: 5, 2: 5} for r in ROLES if r != 'factory'}
        # On s'assure d'avoir une entrée pour la factory
        self.deliveries['factory'] = self.deliveries.get('factory', {})
        # Pipeline de production pour la factory (5 unités programmées pour les semaines 1, 2 et 3)
        self.production_pipeline = {1: 5, 2: 5, 3: 5}

        # Construction de l'état initial (semaine 0)
        self.initial_holding_cost_per_role = {}
        initial_state_data = {
            'week': 0,
            'total_cost': 0,
            'retailer_demand': 0,
            'roles': {}
        }
        for r in ROLES:
            initial_holding_cost = self.roles[r]['inventory'] * self.holding_cost_per_unit
            self.roles[r]['current_cost'] = initial_holding_cost
            self.initial_holding_cost_per_role[r] = initial_holding_cost
            initial_state_data['roles'][r] = {
                'cost': initial_holding_cost,
                'order_placed': 5, # Commande décidée à la semaine 0 (pour demande semaine 1)
                # 'order_placed_last': 5, # SUPPRIMÉ
                'cumulative_cost': initial_holding_cost,
                'inventory': self.roles[r]['inventory'],
                'demand_received': 5,
                'last_outgoing': 5
            }
        initial_state_data['total_cost'] = sum(initial_state_data['roles'][r]['cost'] for r in ROLES)
        self.history.append(initial_state_data)  # Semaine 0 dans l'historique

    # Renvoie le rôle en aval (celui qui passe commande à ce rôle)
    def _up(self, role):
        idx = ROLES.index(role)
        return ROLES[idx+1] if idx+1 < len(ROLES) else None

    # Renvoie le rôle en amont (celui auquel ce rôle passe commande)
    def _down(self, role):
        idx = ROLES.index(role)
        return ROLES[idx-1] if idx-1 >= 0 else None

    # Méthode appelée par l'application lorsqu'un joueur humain passe commande.
    def register_player_order(self, player_role, order_value, player_id=None):
        if not self.roles[player_role]['is_human']:
            print(f"Warning: register_player_order called for non-human role {player_role}")
            return self.get_game_state()
        if self.roles[player_role]['has_ordered_this_turn']:
            print(f"Warning: Player {player_role} a déjà commandé en semaine {self.current_week}")
            state = self.get_game_state()
            state['roles'][player_role]['error'] = "Vous avez déjà commandé pour cette semaine."
            return state
        if order_value < 0:
            state = self.get_game_state()
            state['roles'][player_role]['error'] = "La commande ne peut pas être négative."
            return state
        self.pending_orders[player_role] = order_value
        self.roles[player_role]['has_ordered_this_turn'] = True
        print(f"Commande enregistrée pour {player_role}: {order_value} en semaine {self.current_week}")
        if self._check_all_human_orders_received():
            print(f"Toutes les commandes humaines reçues pour la semaine {self.current_week}. Traitement de la semaine.")
            return self._process_full_week()
        else:
            print(f"Attente des commandes des autres joueurs humains pour la semaine {self.current_week}.")
            return self.get_game_state()

    def _check_all_human_orders_received(self):
        for role, data in self.roles.items():
            if data['is_human'] and not data['has_ordered_this_turn']:
                return False
        return True

    def _process_full_week(self):
        """Processes the simulation for a full week after all human orders are in."""
        print(f"\n--- Processing Week {self.current_week} ---")
        print(f"Pending Human Orders: {self.pending_orders}")
        print(f"Initial Deliveries: {self.deliveries}")
        print(f"Initial Production Pipeline: {self.production_pipeline}")

        week_data = {
            'week': self.current_week,
            'total_cost': 0,
            'retailer_demand': 0, # External demand for the week
            'roles': {r: {'cost': 0, 'order_placed': 0, 'cumulative_cost': 0, 'inventory': 0, 'demand_received': 0, 'is_human': self.roles[r]['is_human'], 'has_ordered_this_turn': self.roles[r]['has_ordered_this_turn']} for r in ROLES}
        }

        # --- Step 0: Determine all decisions for the week FIRST ---
        # Based on the state BEFORE processing arrivals/shipments for the week
        # and using pending human orders.
        decisions_made_this_week = {}
        print("\n--- Step 0: Calculating Decisions ---")
        for r in ROLES:
            role_state = self.roles[r]
            decision_value = 0
            source = ""
            if role_state['is_human']:
                decision_value = self.pending_orders.get(r, 0) # Use submitted human order
                source = "Human"
            else: # AI logic
                on_hand = role_state['inventory']
                backlog = role_state['backlog']
                # Utilise la demande reçue au tour précédent comme base
                demand_basis = role_state['last_order']
                target_inv_level = self.target_stock
                effective_inventory = on_hand - backlog

                # Calcul du stock en transit
                stock_en_route = 0
                if r == 'factory':
                    # Somme de tout ce qui est dans le pipeline de production pour les semaines futures (>= semaine actuelle)
                    stock_en_route = sum(qty for week, qty in self.production_pipeline.items() if week >= self.current_week)
                else:
                    # Somme de toutes les livraisons prévues pour ce rôle pour les semaines futures (>= semaine actuelle)
                    stock_en_route = sum(qty for week, qty in self.deliveries.get(r, {}).items() if week >= self.current_week)

                # Stock projeté = ce qu'on a (ou doit) + ce qui arrive
                projected_inventory = effective_inventory + stock_en_route

                # Quantité nécessaire pour couvrir la demande et atteindre la cible, en tenant compte du stock projeté
                needed_to_cover_demand_and_reach_target = demand_basis + max(0, target_inv_level - projected_inventory)
                decision_value = max(0, needed_to_cover_demand_and_reach_target)
                source = "AI"
                print(f"  AI Logic ({r}): DemandBasis={demand_basis}, Inv={on_hand}, Backlog={backlog}, EffInv={effective_inventory}, EnRoute={stock_en_route}, ProjInv={projected_inventory}, Target={target_inv_level} -> Order={decision_value}")

            decisions_made_this_week[r] = decision_value
            print(f"  Decision for {r} ({source}): {decision_value}")
        print(f"Decisions Calculated: {decisions_made_this_week}")

        shipments_made_this_week = {} # Track shipments made in Step 3

        # --- Process Roles Sequentially (Steps 1-4: Arrivals, Demand Calc, Fulfillment, Costs) ---
        print("\n--- Steps 1-4: Processing Roles Sequentially ---")

        for r in ROLES:
            role_state = self.roles[r]
            print(f"\nProcessing Role: {r.upper()}")
            print(f"  State Before Arrivals: Inv={role_state['inventory']}, Backlog={role_state['backlog']}")
            arrival_week_key = self.current_week

            # 1) Réception des livraisons et production terminée
            # 1a) Livraisons standard (pour tous sauf factory potentiellement)
            arrived_delivery = self.deliveries[r].pop(arrival_week_key, 0)
            role_state['inventory'] += arrived_delivery
            print(f"  Step 1a: Received standard delivery: {arrived_delivery}")

            # 1b) Réception de la production terminée (Factory)
            if r == 'factory':
                # Récupérer ce qui était en Step 1 la semaine précédente (clé 1)
                # Note: Le pipeline est mis à jour à la FIN de la semaine, donc ce qui est en clé 1
                # au début de CETTE semaine est ce qui a été produit il y a 2 semaines et arrive maintenant.
                arrived_production = self.production_pipeline.get(1, 0)
                role_state['inventory'] += arrived_production
                print(f"  Step 1b: Factory received {arrived_production} from production Step 1.")
                # Le pipeline sera mis à jour à la fin de la semaine (Step 6)

            print(f"  Step 1: State After Arrivals: Inv={role_state['inventory']}")

            # 2) Determine demand for THIS week
            current_demand = 0
            if r == 'retailer':
                # Retailer demand comes from the external customer
                if self.current_week == 1:
                    current_demand = self.initial_demand
                else:
                    # Utilisation d'une loi normale (moyenne=6, écart-type=2) pour la demande
                    # Assure que la demande est un entier >= 0
                    demand_mean = 15 # Augmentation de la moyenne pour dépasser 12
                    demand_std_dev = 4 # Augmentation de l'écart-type pour plus de variabilité
                    current_demand = max(0, int(np.random.normal(demand_mean, demand_std_dev)))
                week_data['retailer_demand'] = current_demand # Store the external demand
            else:
                # Demand comes from the PRE-CALCULATED decision of the downstream role
                downstream_role = self._down(r)
                # Use the decisions calculated in Step 0
                current_demand = decisions_made_this_week.get(downstream_role, 0) # Default 0 if no downstream

            role_state['last_order'] = current_demand # Update state for next week's AI calc / display
            week_data['roles'][r]['demand_received'] = current_demand # Record history
            downstream_role_for_demand = self._down(r) if r != 'retailer' else 'CUSTOMER'
            print(f"  Step 2: Demand from {downstream_role_for_demand} = {current_demand} (Based on pre-calculated decision: {decisions_made_this_week.get(self._down(r), 'N/A') if r != 'retailer' else 'External'})")

            # 3) Satisfaction de la demande et mise à jour du backlog
            total_demand_to_meet = current_demand + role_state['backlog']
            shipment_amount = min(role_state['inventory'], total_demand_to_meet)
            role_state['inventory'] -= shipment_amount
            role_state['backlog'] = total_demand_to_meet - shipment_amount
            role_state['last_outgoing'] = shipment_amount
            shipments_made_this_week[r] = shipment_amount
            week_data['roles'][r]['inventory'] = role_state['inventory'] # Record history
            week_data['roles'][r]['backlog'] = role_state['backlog'] # AJOUT: Record backlog history
            print(f"  Step 3: Fulfilled={shipment_amount}, New Backlog={role_state['backlog']}, Final Inv={role_state['inventory']}")

            # 4) Calcul des coûts (stockage et backlog)
            holding_cost = role_state['inventory'] * self.holding_cost_per_unit
            backlog_cost = role_state['backlog'] * self.backlog_cost_per_unit
            cost_this_week = holding_cost + backlog_cost
            role_state['week_cost'] = cost_this_week
            role_state['current_cost'] += cost_this_week
            week_data['roles'][r]['cost'] = cost_this_week
            week_data['roles'][r]['cumulative_cost'] = role_state['current_cost']
            print(f"  Step 4: Week Cost={cost_this_week} (Holding={holding_cost}, Backlog={backlog_cost}), Cumulative Cost={role_state['current_cost']}")

            # --- Step 5 (Decision) is now done BEFORE this loop ---
            # We just need to record the pre-calculated decision in the state and history
            decision_this_week = decisions_made_this_week.get(r, 0)
            role_state['order_placed'] = decision_this_week # Update state
            week_data['roles'][r]['order_placed'] = decision_this_week # Record history
            print(f"  Step 5 (Action): Recorded Order Placed = {decision_this_week}")

        # --- Step 6: Post-Processing - Schedule Deliveries/Production ---
        # Based on shipments made (Step 3) and decisions made (Step 0)
        print("\n--- Step 6: Scheduling Deliveries/Production ---")
        for r in ROLES:
            decision_this_week = decisions_made_this_week.get(r, 0) # Use pre-calculated decision
            # --- Mise à jour du pipeline de production (Factory) ---
            if r == 'factory':
                # Récupérer la décision de production pour cette semaine (calculée en Step 0)
                production_quantity = decision_this_week
                print(f"  Factory decided to produce: {production_quantity}")

                # Mettre à jour le pipeline pour la SEMAINE PROCHAINE
                # Ce qui était en Step 2 passe en Step 1 (arrivera dans 1 semaine)
                next_step1 = self.production_pipeline.get(2, 0)
                # La nouvelle production (décidée cette semaine) entre en Step 2 (arrivera dans 2 semaines)
                next_step2 = production_quantity
                # Mettre à jour le dictionnaire du pipeline
                self.production_pipeline = {1: next_step1, 2: next_step2}
                print(f"  Updated Production Pipeline for next week: Step 1={next_step1}, Step 2={next_step2}")

            # --- Planification des livraisons pour les autres rôles ---
            # Other roles schedule delivery for their downstream customer based on shipment made
            downstream_role = self._down(r)
            if downstream_role:
                shipment_amount = shipments_made_this_week.get(r, 0) # Use shipment from Step 3
                if shipment_amount > 0:
                    print(f"  {r.capitalize()} shipped {shipment_amount} to {downstream_role.capitalize()}")
                    actual_transport_delay = max(1, self.transport_delay)
                    # Arrival week is when it becomes available in inventory (start of the week)
                    # Shipped week i, delay d -> available start of week i + d + 1
                    delivery_arrival_week = self.current_week + actual_transport_delay + 1
                    self.deliveries[downstream_role].setdefault(delivery_arrival_week, 0)
                    self.deliveries[downstream_role][delivery_arrival_week] += shipment_amount
                    print(f"    Scheduled for arrival at {downstream_role.capitalize()} in week {delivery_arrival_week}")

        print(f"\nFinal Deliveries Schedule: {self.deliveries}")
        print(f"Final Production Schedule: {self.production_pipeline}")

        week_data['total_cost'] = sum(week_data['roles'][r]['cost'] for r in ROLES)
        self.history.append(week_data)
        self.pending_orders.clear()
        # Reset turn-based states for next week
        for r in ROLES:
            if self.roles[r]['is_human']:
                self.roles[r]['has_ordered_this_turn'] = False
            # SUPPRIMÉ: Mise à jour de order_placed_last n'est plus nécessaire
            # if r != 'factory':
            #     self.roles[r]['order_placed_last'] = self.roles[r]['order_placed']
        self.current_week += 1
        print(f"--- End Processing Week {self.current_week - 1} ---")
        return self.get_game_state() # Return the state for the *start* of the new week

    def get_role_data(self, role):
        d = self.roles[role]
        current_sim_week = self.current_week
        display_week_cost = d['week_cost']
        if len(self.history) == 1:
            display_week_cost = self.initial_holding_cost_per_role[role]
        arrival_week_1_key = current_sim_week
        arrival_week_2_key = current_sim_week + 1
        incoming_week_1 = 0
        incoming_week_2 = 0
        incoming_week_1 = 0 # Arrivée semaine prochaine (standard)
        incoming_week_2 = 0 # Arrivée dans 2 semaines (standard)
        production_step1 = 0 # Production arrivant semaine prochaine (Factory)
        production_step2 = 0 # Production arrivant dans 2 semaines (Factory)

        if role == 'factory':
            # Pour l'usine, lire l'état actuel du pipeline (qui représente les arrivées futures)
            # Ce qui est en clé 1 arrivera au début de la semaine prochaine (current_week + 1)
            production_step1 = self.production_pipeline.get(1, 0)
            # Ce qui est en clé 2 arrivera au début de la semaine d'après (current_week + 2)
            production_step2 = self.production_pipeline.get(2, 0)
        else:
            # Pour les autres rôles, lire les livraisons prévues
            incoming_week_1 = self.deliveries[role].get(arrival_week_1_key, 0) # Arrivée semaine current_week
            incoming_week_2 = self.deliveries[role].get(arrival_week_2_key, 0) # Arrivée semaine current_week + 1

        return {
            'role': role,
            'stock': d['inventory'],
            'backlog': d['backlog'],
            'current_cost': d['current_cost'],
            'week_cost': display_week_cost,
            'current_week': current_sim_week - 1, # Afficher la semaine qui vient de se terminer
            'duration': self.duration,
            'customer_order': d['last_order'], # Commande reçue cette semaine
            'outgoing': d['last_outgoing'], # Expédié cette semaine
            'incoming_week_1': incoming_week_1, # Livraison arrivant semaine prochaine (non-factory)
            'incoming_week_2': incoming_week_2, # Livraison arrivant dans 2 semaines (non-factory)
            'production_step1': production_step1, # Production arrivant semaine prochaine (factory)
            'production_step2': production_step2, # Production arrivant dans 2 semaines (factory)
            'nickname': d['nickname'],
            'assigned': d['assigned'],
            'is_human': d['is_human'],
            'has_ordered_this_turn': d['has_ordered_this_turn']
        }

    def get_history(self):
        return self.history

    def get_game_state(self):
        game_state = {
            'week': self.current_week,
            'roles': {}
        }
        for role in ROLES:
            game_state['roles'][role] = self.get_role_data(role)
        return game_state

