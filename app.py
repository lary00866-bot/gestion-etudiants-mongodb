import streamlit as st
from pymongo import MongoClient
from bson.objectid import ObjectId

# ----------------------------------------------------
# 1. Connexion à MongoDB
# ----------------------------------------------------
@st.cache_resource
def initialiser_connexion():
    uri = st.secrets["MONGO_URI"]
    client = MongoClient(uri)
    return client

client = initialiser_connexion()
db = client["gestion_scolaire_db"]
collection_etudiants = db["etudiants"]

# ----------------------------------------------------
# 2. Configuration & Style CSS (Modèle Centré)
# ----------------------------------------------------
st.set_page_config(page_title="Gestion des Étudiants", layout="wide")

st.markdown("""
    <style>
    /* Centrage et contrôle de la largeur du bloc principal */
    .block-container {
        max-width: 950px !important;
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
    }
    /* Style Gris, Majuscule et Gras uniforme pour tous les titres */
    .titre-section {
        font-size: 14px !important;
        font-weight: bold !important;
        color: #666666 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.5px;
        margin-bottom: 8px !important;
        margin-top: 0px !important;
    }
    </style>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# Fonctions d'aide (Auto-incrémentation & Performance)
# ----------------------------------------------------
def generer_prochain_numero():
    """Génère automatiquement le prochain numéro au format ETU-XXX en cherchant le max actuel"""
    tous = list(collection_etudiants.find({}, {"numero": 1}))
    if not tous:
        return "ETU-001"
    
    max_num = 0
    for doc in tous:
        num_str = doc.get("numero", "")
        if num_str.startswith("ETU-"):
            try:
                chiffre = int(num_str.split("-")[1])
                if chiffre > max_num:
                    max_num = chiffre
            except (IndexError, ValueError):
                continue
    return f"ETU-{(max_num + 1):03d}"

# Initialisation des états
if "etudiant_a_modifier" not in st.session_state:
    st.session_state.etudiant_a_modifier = None

etu_sel = st.session_state.etudiant_a_modifier


# ----------------------------------------------------
# BLOC 1 : INFORMATIONS ÉTUDIANT
# ----------------------------------------------------
st.markdown('<p class="titre-section">INFORMATIONS ÉTUDIANT</p>', unsafe_allow_html=True)

col_form, col_space, col_actions = st.columns([3.6, 0.2, 1.2])

with col_form:
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            # Génération auto si c'est un nouvel étudiant
            num_defaut = etu_sel["numero"] if etu_sel else generer_prochain_numero()
            numero = st.text_input("Numéro :", value=num_defaut, disabled=etu_sel is not None)
            nom = st.text_input("Nom :", value=etu_sel["nom"] if etu_sel else "")
            prenom = st.text_input("Prénom :", value=etu_sel["prenom"] if etu_sel else "")
        with c2:
            age = st.number_input("Âge :", min_value=5, max_value=100, value=etu_sel["age"] if etu_sel else 20)
            classe = st.text_input("Classe :", value=etu_sel["classe"] if etu_sel else "")
            moyenne = st.number_input("Moyenne :", min_value=0.0, max_value=20.0, value=etu_sel["moyenne"] if etu_sel else 10.0, step=0.1)

with col_actions:
    st.write("##") # Alignement vertical
    
    # Action : AJOUTER
    if st.button("Ajouter", use_container_width=True, disabled=etu_sel is not None):
        if numero.strip() == "" or nom.strip() == "" or prenom.strip() == "":
            st.error("Champs obligatoires manquants.")
        else:
            if collection_etudiants.find_one({"numero": numero.strip()}):
                st.error("Ce numéro existe déjà.")
            else:
                nouvel_etudiant = {
                    "numero": numero.strip(), 
                    "nom": nom.strip(), 
                    "prenom": prenom.strip(),
                    "age": int(age), 
                    "classe": classe.strip(), 
                    "moyenne": float(moyenne)
                }
                collection_etudiants.insert_one(nouvel_etudiant)
                st.rerun()

    # Mode Édition : Enregistrer / Annuler
    if etu_sel:
        if st.button("Enregistrer", use_container_width=True, type="primary"):
            collection_etudiants.update_one(
                {"_id": etu_sel["_id"]},
                {"$set": {"nom": nom.strip(), "prenom": prenom.strip(), "age": int(age), "classe": classe.strip(), "moyenne": float(moyenne)}}
            )
            st.session_state.etudiant_a_modifier = None
            st.rerun()
            
        if st.button("Annuler", use_container_width=True):
            st.session_state.etudiant_a_modifier = None
            st.rerun()
            
    # Mode Recherche Ciblée Ultra-Rapide (Idéal pour +1000 élèves)
    else:
        st.markdown("**Gestion rapide**")
        # Le champ est pré-rempli avec "ETU-", l'utilisateur n'a plus qu'à taper le chiffre
        id_recherche = st.text_input("Entrer Numéro :", value="ETU-", placeholder="Ex: ETU-001", label_visibility="collapsed")
        
        # On n'effectue la recherche que si l'utilisateur a tapé plus loin que "ETU-"
        if id_recherche.strip() and id_recherche.strip() != "ETU-":
            etudiant_cible = collection_etudiants.find_one({"numero": id_recherche.strip()})
            if etudiant_cible:
                st.caption(f"🎯 {etudiant_cible['nom']} {etudiant_cible['prenom']}")
                
                if st.button("Modifier", use_container_width=True):
                    st.session_state.etudiant_a_modifier = etudiant_cible
                    st.rerun()
                
                if st.button("Supprimer", use_container_width=True):
                    collection_etudiants.delete_one({"_id": etudiant_cible["_id"]})
                    st.rerun()
            else:
                st.caption("⚠️ Code introuvable")

st.write("###")

# ----------------------------------------------------
# BLOC 2 : LISTE DES ÉTUDIANTS
# ----------------------------------------------------
col_titre_liste, col_recherche = st.columns([2, 2])

with col_titre_liste:
    st.markdown('<p class="titre-section">LISTE DES ÉTUDIANTS</p>', unsafe_allow_html=True)

with col_recherche:
    recherche = st.text_input("Filtrer", placeholder="🔍 Filtrer par nom, prénom ou classe...", label_visibility="collapsed")

# Filtrage et limite de performance
filtre = {}
if recherche:
    filtre = {
        "$or": [
            {"nom": {"$regex": recherche, "$options": "i"}},
            {"prenom": {"$regex": recherche, "$options": "i"}},
            {"classe": {"$regex": recherche, "$options": "i"}}
        ]
    }

etudiants_filtres = list(collection_etudiants.find(filtre).limit(100))

with st.container(border=True):
    if not etudiants_filtres:
        st.info("Aucun élève trouvé.")
    else:
        if not recherche:
            st.caption("💡 *Affichage limité aux 100 premiers résultats pour garantir la fluidité. Utilisez le filtre pour chercher un élève précis.*")
        
        donnees_tableau = []
        for e in etudiants_filtres:
            donnees_tableau.append({
                "Numéro": e.get("numero"),
                "Nom": e.get("nom"),
                "Prénom": e.get("prenom", ""),
                "Âge": e.get("age"),
                "Classe": e.get("classe"),
                "Moyenne": e.get("moyenne")
            })
        st.dataframe(donnees_tableau, use_container_width=True, hide_index=True)