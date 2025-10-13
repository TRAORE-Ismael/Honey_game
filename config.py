import os

# Flask App Configuration
# IMPORTANT: Change this in production and load from environment variable!
SECRET_KEY = os.environ.get('SECRET_KEY', 'ton_secret_key_REPLACE_ME')
# DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() in ('true', '1', 't') # Temporarily disabled env var check
DEBUG = True # Force debug mode for diagnostics

# Honey Game Parameters
INITIAL_DEMAND   = 4    # Demande client fixe en semaine 1
PRICE_PER_UNIT   = 5
TARGET_STOCK     = 12   # stock initial et politique IA
TRANSPORT_DELAY  = 1    # 1 semaine
PRODUCTION_DELAY = 2    # 2 semaines pour la production usine
HOLDING_COST_PER_UNIT = 5 # Coût par unité en stock par semaine
BACKLOG_COST_PER_UNIT = 25 # Coût par unité en rupture par semaine