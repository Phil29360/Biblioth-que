# -*- coding: utf-8 -*-
"""Ma Bibliothèque — gestion de bibliothèque personnelle (Streamlit).

Sections : Bibliothèque (par genre), À lire, Idées de lecture, Prêts,
Sauvegarde et Export imprimable (PDF / HTML).

Lancement :  streamlit run app.py
Les fichiers de données (bibliotheque.json, a_lire.json, idees_lecture.json,
prets.json) sont lus/écrits dans le dossier de l'application ; les sauvegardes
horodatées vont dans le sous-dossier sauvegardes/.
"""

import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

try:
    from fpdf import FPDF
    FPDF_DISPONIBLE = True
except ImportError:
    FPDF_DISPONIBLE = False


# --------------------------------------------------------------------------
# Configuration et stockage
# --------------------------------------------------------------------------
DOSSIER = Path(__file__).resolve().parent
DOSSIER_SAUVEGARDES = DOSSIER / "sauvegardes"
DOSSIER_SAUVEGARDES.mkdir(exist_ok=True)

NOM_BIBLIOTHEQUE = "bibliotheque.json"
NOM_A_LIRE = "a_lire.json"
NOM_IDEES = "idees_lecture.json"
NOM_PRETS = "prets.json"
NB_SAUVEGARDES_CONSERVEES = 30

AUJOURDHUI = datetime.now().strftime("%Y-%m-%d")


def chemin(nom_fichier):
    return DOSSIER / nom_fichier


def charger(nom_fichier, defaut):
    fichier = chemin(nom_fichier)
    if not fichier.exists():
        return defaut
    try:
        return json.loads(fichier.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return defaut


def ecrire_json(fichier, contenu):
    fichier = Path(fichier)
    temporaire = fichier.with_suffix(".tmp")
    temporaire.write_text(
        json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    os.replace(temporaire, fichier)


def sauver(nom_fichier, contenu):
    ecrire_json(chemin(nom_fichier), contenu)


def sauver_avec_backup(nom_fichier, contenu):
    sauver(nom_fichier, contenu)
    horodatage = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    try:
        shutil.copy(
            chemin(nom_fichier),
            DOSSIER_SAUVEGARDES / f"{Path(nom_fichier).stem}_{horodatage}.json",
        )
        anciennes = sorted(DOSSIER_SAUVEGARDES.glob(f"{Path(nom_fichier).stem}_*.json"))
        for vieille in anciennes[:-NB_SAUVEGARDES_CONSERVEES]:
            vieille.unlink(missing_ok=True)
    except OSError:
        pass


# --------------------------------------------------------------------------
# Données
# --------------------------------------------------------------------------
def normaliser_livre(brut):
    """Uniformise les anciens enregistrements (lu / À_lire / Ajouté_le)."""
    livre = {
        "Auteur": str(brut.get("Auteur") or "").strip(),
        "Titre": str(brut.get("Titre") or "").strip(),
        "Catégorie": str(brut.get("Catégorie") or "").strip() or "Non classé",
        "lu": True,
        "Ajouté_le": brut.get("Ajouté_le") or AUJOURDHUI,
    }
    livre["_id"] = brut.get("_id") or uuid.uuid4().hex
    return livre


def normaliser_simple(brut):
    livre = {
        "Auteur": str(brut.get("Auteur") or "").strip(),
        "Titre": str(brut.get("Titre") or "").strip(),
        "Catégorie": str(brut.get("Catégorie") or "").strip() or "Non classé",
        "Ajouté_le": brut.get("Ajouté_le") or AUJOURDHUI,
    }
    livre["_id"] = brut.get("_id") or uuid.uuid4().hex
    return livre


def propre(liste):
    """Retire l'identifiant interne avant l'écriture sur disque."""
    return [{k: v for k, v in livre.items() if not k.startswith("_")} for livre in liste]


def trouver(liste, id_livre):
    return next((l for l in liste if l.get("_id") == id_livre), None)


def charger_donnees():
    if "bibliotheque" not in st.session_state:
        st.session_state.bibliotheque = [
            normaliser_livre(l) for l in charger(NOM_BIBLIOTHEQUE, [])
        ]
        st.session_state.a_lire = [
            normaliser_simple(l) for l in charger(NOM_A_LIRE, [])
        ]
        st.session_state.idees = [
            normaliser_simple(l) for l in charger(NOM_IDEES, [])
        ]
        st.session_state.prets = [
            {**p, "_id": p.get("_id") or uuid.uuid4().hex}
            for p in charger(NOM_PRETS, [])
        ]


def tri_livres(livres):
    return sorted(
        livres,
        key=lambda l: (l["Auteur"].lower(), l["Titre"].lower()),
    )


def auteurs_connus():
    tous = {l["Auteur"] for l in st.session_state.bibliotheque}
    tous |= {l["Auteur"] for l in st.session_state.a_lire}
    return sorted(a for a in tous if a)


def categories_connues():
    cats = {l["Catégorie"] for l in st.session_state.bibliotheque}
    cats |= {l["Catégorie"] for l in st.session_state.a_lire}
    return sorted(c for c in cats if c)


def titres_pretees():
    return {p["Titre"] for p in st.session_state.prets}


# --------------------------------------------------------------------------
# Export imprimable
# --------------------------------------------------------------------------
def texte_pdf(ligne):
    ligne = ligne.replace("\u2014", "-").replace("\u2013", "-")
    return ligne.encode("latin-1", "replace").decode("latin-1")


def grouper_livres(livres, grouper_par):
    groupes = {}
    cle_groupe = "Catégorie" if grouper_par == "genre" else "Auteur"
    for livre in livres:
        groupes.setdefault(livre[cle_groupe], []).append(livre)
    return groupes


def ligne_groupee(livre, grouper_par):
    if grouper_par == "auteur":
        return f"   {livre['Titre']} ({livre['Catégorie']})"
    return f"   {livre['Auteur']} — {livre['Titre']}"


def generer_pdf(livres, titre_document, grouper_par="genre"):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, texte_pdf(titre_document), ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0, 8, texte_pdf(f"{len(livres)} livre(s) — édité le {AUJOURDHUI}"),
        ln=True, align="C",
    )
    pdf.ln(4)

    groupes = grouper_livres(livres, grouper_par)
    for groupe in sorted(groupes, key=str.lower):
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, texte_pdf(groupe), ln=True)
        pdf.set_font("Helvetica", "", 11)
        for livre in tri_livres(groupes[groupe]):
            pdf.set_x(10)
            pdf.multi_cell(0, 6, texte_pdf(ligne_groupee(livre, grouper_par)))
        pdf.ln(2)
    return bytes(pdf.output())


def generer_html(livres, titre_document, grouper_par="genre"):
    groupes = grouper_livres(livres, grouper_par)

    sections = []
    for groupe in sorted(groupes, key=str.lower):
        lignes = "".join(
            f"<li>{ligne_groupee(livre, grouper_par).strip()}</li>"
            for livre in tri_livres(groupes[groupe])
        )
        sections.append(f"<h2>{groupe}</h2><ul>{lignes}</ul>")

    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>{titre_document}</title>
<style>
 body {{ font-family: Georgia, serif; margin: 2cm; color: #222; }}
 h1 {{ text-align: center; }}
 .meta {{ text-align: center; color: #666; margin-bottom: 2em; }}
 h2 {{ border-bottom: 1px solid #999; padding-bottom: 4px; margin-top: 1.5em; }}
 li {{ margin: 3px 0; }}
 @media print {{ .no-print {{ display: none; }} }}
</style></head><body>
<h1>{titre_document}</h1>
<p class="meta">{len(livres)} livre(s) — édité le {AUJOURDHUI}</p>
{''.join(sections)}
</body></html>"""


# --------------------------------------------------------------------------
# Petits composants d'interface
# --------------------------------------------------------------------------
def carte_livre(livre, prete=False):
    badge = " · 🔴 prêté" if prete else ""
    st.markdown(f"**{livre['Titre']}** — *{livre['Auteur']}* · {livre['Catégorie']}{badge}")


def champ_auteur(cle):
    existants = auteurs_connus()
    choix = st.selectbox("Auteur existant", [""] + existants, key=f"{cle}-auteur-select")
    libre = st.text_input("Ou nouvel auteur", key=f"{cle}-auteur-libre")
    return libre.strip() or choix.strip()


def champ_categorie(cle):
    existants = categories_connues()
    choix = st.selectbox("Genre existant", [""] + existants, key=f"{cle}-cat-select")
    libre = st.text_input("Ou nouveau genre", key=f"{cle}-cat-libre")
    return libre.strip() or choix.strip() or "Non classé"


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_accueil():
    st.title("📚 Ma Bibliothèque")
    n_biblio = len(st.session_state.bibliotheque)
    n_a_lire = len(st.session_state.a_lire)
    n_idees = len(st.session_state.idees)
    n_prets = len(st.session_state.prets)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📚 Bibliothèque", n_biblio)
    c2.metric("📖 À lire", n_a_lire)
    c3.metric("💡 Idées", n_idees)
    c4.metric("🤝 Prêts", n_prets)

    genres = {}
    for livre in st.session_state.bibliotheque:
        genres[livre["Catégorie"]] = genres.get(livre["Catégorie"], 0) + 1
    if genres:
        st.subheader("Répartition par genre")
        for genre, nombre in sorted(genres.items(), key=lambda x: (-x[1], x[0])):
            st.write(f"**{genre}** : {nombre} livre(s)")
    st.info("💡 Utilisez le menu à gauche pour naviguer.")


def page_bibliotheque():
    st.subheader("📚 Ma bibliothèque")
    if not st.session_state.bibliotheque:
        st.info("Bibliothèque vide. Ajoutez un livre ou cochez « Lu » dans « À lire ».")
        return

    c1, c2 = st.columns([2, 3])
    genre_filtre = c1.selectbox("Genre", ["Tous les genres"] + categories_connues())
    recherche = c2.text_input("🔍 Rechercher (titre ou auteur)").lower().strip()

    livres = st.session_state.bibliotheque
    if genre_filtre != "Tous les genres":
        livres = [l for l in livres if l["Catégorie"] == genre_filtre]
    if recherche:
        livres = [
            l for l in livres
            if recherche in l["Titre"].lower() or recherche in l["Auteur"].lower()
        ]

    st.caption(f"{len(livres)} livre(s) affiché(s)")
    pretes = titres_pretees()

    par_genre = {}
    for livre in livres:
        par_genre.setdefault(livre["Catégorie"], []).append(livre)

    for genre in sorted(par_genre):
        nb = len(par_genre[genre])
        with st.expander(f"📖 {genre} ({nb})", expanded=len(par_genre) <= 3):
            par_auteur = {}
            for livre in par_genre[genre]:
                par_auteur.setdefault(livre["Auteur"], []).append(livre)
            for auteur in sorted(par_auteur, key=str.lower):
                st.markdown(f"👤 **{auteur}** ({len(par_auteur[auteur])})")
                for livre in tri_livres(par_auteur[auteur]):
                    id_livre = livre["_id"]
                    col1, col2, col3 = st.columns([6, 1, 1])
                    with col1:
                        carte_livre(livre, prete=livre["Titre"] in pretes)
                    with col2:
                        if st.button("✏️", key=f"mod-{id_livre}", help="Modifier"):
                            st.session_state.edition = id_livre
                    with col3:
                        if st.button("🗑️", key=f"sup-{id_livre}", help="Supprimer"):
                            st.session_state.bibliotheque = [
                                l for l in st.session_state.bibliotheque
                                if l["_id"] != id_livre
                            ]
                            sauver_avec_backup(
                                NOM_BIBLIOTHEQUE, propre(st.session_state.bibliotheque)
                            )
                            st.rerun()

    if st.session_state.get("edition"):
        livre = trouver(st.session_state.bibliotheque, st.session_state.edition)
        if livre:
            with st.form("form-edition"):
                st.write(f"Modifier **{livre['Titre']}**")
                auteur = st.text_input("Auteur", value=livre["Auteur"])
                titre = st.text_input("Titre", value=livre["Titre"])
                categorie = st.text_input("Genre", value=livre["Catégorie"])
                if st.form_submit_button("Enregistrer"):
                    if auteur.strip() and titre.strip():
                        livre.update({
                            "Auteur": auteur.strip(),
                            "Titre": titre.strip(),
                            "Catégorie": categorie.strip() or "Non classé",
                            "lu": True,
                        })
                        sauver_avec_backup(
                            NOM_BIBLIOTHEQUE, propre(st.session_state.bibliotheque)
                        )
                        st.session_state.edition = None
                        st.rerun()
                    else:
                        st.warning("Auteur et titre sont obligatoires.")
            if st.button("Annuler"):
                st.session_state.edition = None
                st.rerun()


def page_a_lire():
    st.subheader("📖 Livres à lire (achetés)")
    st.caption("Cochez « Lu » quand le livre est terminé : il passera dans la bibliothèque.")

    with st.form("form-a-lire"):
        auteur = champ_auteur("al")
        titre = st.text_input("Titre", key="al-titre")
        categorie = champ_categorie("al")
        if st.form_submit_button("➕ Ajouter à lire"):
            if auteur and titre.strip():
                st.session_state.a_lire.append(normaliser_simple({
                    "Auteur": auteur,
                    "Titre": titre.strip(),
                    "Catégorie": categorie,
                    "Ajouté_le": AUJOURDHUI,
                }))
                sauver(NOM_A_LIRE, propre(st.session_state.a_lire))
                st.rerun()
            else:
                st.warning("Auteur et titre sont obligatoires.")

    if not st.session_state.a_lire:
        st.info("Aucun livre à lire.")
        return

    for livre in list(st.session_state.a_lire):
        id_livre = livre["_id"]
        col1, col2, col3 = st.columns([6, 1, 1])
        with col1:
            carte_livre(livre)
        with col2:
            if st.checkbox("Lu", key=f"lu-{id_livre}", help="Terminé → bibliothèque"):
                st.session_state.a_lire = [
                    l for l in st.session_state.a_lire if l["_id"] != id_livre
                ]
                st.session_state.bibliotheque.append({**livre, "lu": True})
                sauver_avec_backup(
                    NOM_BIBLIOTHEQUE, propre(st.session_state.bibliotheque)
                )
                sauver(NOM_A_LIRE, propre(st.session_state.a_lire))
                st.rerun()
        with col3:
            if st.button("🗑️", key=f"sup-al-{id_livre}", help="Supprimer"):
                st.session_state.a_lire = [
                    l for l in st.session_state.a_lire if l["_id"] != id_livre
                ]
                sauver(NOM_A_LIRE, propre(st.session_state.a_lire))
                st.rerun()


def page_idees():
    st.subheader("💡 Idées de lecture")
    st.caption("Les livres que vous aimeriez acheter ou découvrir plus tard.")

    with st.form("form-idee"):
        auteur = st.text_input("Auteur", key="idee-auteur")
        titre = st.text_input("Titre", key="idee-titre")
        categorie = st.text_input("Genre (facultatif)", key="idee-cat")
        if st.form_submit_button("💾 Ajouter l'idée"):
            if auteur.strip() and titre.strip():
                st.session_state.idees.append(normaliser_simple({
                    "Auteur": auteur.strip(),
                    "Titre": titre.strip(),
                    "Catégorie": categorie.strip() or "Non classé",
                    "Ajouté_le": AUJOURDHUI,
                }))
                sauver(NOM_IDEES, propre(st.session_state.idees))
                st.rerun()
            else:
                st.warning("Auteur et titre sont obligatoires.")

    if not st.session_state.idees:
        st.info("Aucune idée de lecture.")
        return

    for idee in list(st.session_state.idees):
        id_idee = idee["_id"]
        col1, col2, col3 = st.columns([6, 1, 1])
        with col1:
            carte_livre(idee)
        with col2:
            if st.button("📖", key=f"vers-al-{id_idee}", help="Déplacer vers « À lire »"):
                st.session_state.idees = [
                    l for l in st.session_state.idees if l["_id"] != id_idee
                ]
                st.session_state.a_lire.append(idee)
                sauver(NOM_A_LIRE, propre(st.session_state.a_lire))
                sauver(NOM_IDEES, propre(st.session_state.idees))
                st.rerun()
        with col3:
            if st.button("🗑️", key=f"sup-idee-{id_idee}", help="Supprimer"):
                st.session_state.idees = [
                    l for l in st.session_state.idees if l["_id"] != id_idee
                ]
                sauver(NOM_IDEES, propre(st.session_state.idees))
                st.rerun()

    if FPDF_DISPONIBLE and st.button("📄 Exporter les idées en PDF"):
        pdf = generer_pdf(st.session_state.idees, "Idées de lecture")
        st.download_button("⬇️ Télécharger le PDF", pdf, "idees_lecture.pdf", "application/pdf")


def page_prets():
    st.subheader("🤝 Prêts")

    if not st.session_state.bibliotheque:
        st.info("Ajoutez des livres à la bibliothèque avant de gérer les prêts.")
    else:
        with st.form("form-pret"):
            titres = [
                f"{l['Titre']} — {l['Auteur']}"
                for l in tri_livres(st.session_state.bibliotheque)
            ]
            choix = st.selectbox("Livre à prêter", titres)
            personne = st.text_input("Prêté à")
            date_pret = st.date_input("Date du prêt")
            if st.form_submit_button("💾 Enregistrer le prêt"):
                if personne.strip():
                    titre_choisi = choix.split(" — ")[0]
                    auteur = next(
                        (l["Auteur"] for l in st.session_state.bibliotheque
                         if l["Titre"] == titre_choisi), ""
                    )
                    st.session_state.prets.append({
                        "_id": uuid.uuid4().hex,
                        "Titre": titre_choisi,
                        "Auteur": auteur,
                        "Personne": personne.strip(),
                        "Date": date_pret.strftime("%Y-%m-%d"),
                    })
                    sauver(NOM_PRETS, propre(st.session_state.prets))
                    st.rerun()
                else:
                    st.warning("Indiquez le nom de la personne.")

    st.write("### Prêts en cours")
    if not st.session_state.prets:
        st.info("Aucun prêt en cours.")
        return

    for pret in list(st.session_state.prets):
        col1, col2, col3 = st.columns([6, 3, 1])
        with col1:
            st.markdown(f"**{pret['Titre']}** — *{pret.get('Auteur', '')}*")
        with col2:
            st.markdown(f"👤 {pret['Personne']} · 📅 {pret['Date']}")
        with col3:
            if st.button("🔙", key=f"retour-{pret['_id']}", help="Marquer le retour"):
                st.session_state.prets = [
                    p for p in st.session_state.prets if p["_id"] != pret["_id"]
                ]
                sauver(NOM_PRETS, propre(st.session_state.prets))
                st.rerun()


def page_sauvegarde():
    st.subheader("💾 Sauvegarde")

    complet = {
        "bibliotheque": propre(st.session_state.bibliotheque),
        "a_lire": propre(st.session_state.a_lire),
        "idees_lecture": propre(st.session_state.idees),
        "prets": propre(st.session_state.prets),
    }
    st.download_button(
        "⬇️ Télécharger la sauvegarde complète (JSON)",
        json.dumps(complet, ensure_ascii=False, indent=2),
        f"sauvegarde_complete_{AUJOURDHUI}.json",
        "application/json",
    )
    st.download_button(
        "⬇️ Télécharger uniquement bibliotheque.json",
        json.dumps(complet["bibliotheque"], ensure_ascii=False, indent=2),
        "bibliotheque.json",
        "application/json",
    )

    st.write("### Restaurer")
    fichier = st.file_uploader("Fichier de sauvegarde JSON", type="json")
    if fichier is not None:
        try:
            contenu = json.loads(fichier.read().decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            st.error("Fichier JSON invalide.")
            return
        if isinstance(contenu, dict) and "bibliotheque" in contenu:
            description = "sauvegarde complète (bibliothèque, à lire, idées, prêts)"
        elif isinstance(contenu, list):
            description = "liste de livres (sera chargée dans la bibliothèque)"
        else:
            st.error("Format non reconnu.")
            return
        if st.button(f"♻️ Restaurer : {description}"):
            if isinstance(contenu, dict):
                st.session_state.bibliotheque = [
                    normaliser_livre(l) for l in contenu.get("bibliotheque", [])
                ]
                st.session_state.a_lire = [
                    normaliser_simple(l) for l in contenu.get("a_lire", [])
                ]
                st.session_state.idees = [
                    normaliser_simple(l) for l in contenu.get("idees_lecture", [])
                ]
                st.session_state.prets = [
                    {**p, "_id": p.get("_id") or uuid.uuid4().hex}
                    for p in contenu.get("prets", [])
                ]
                sauver_avec_backup(NOM_BIBLIOTHEQUE, propre(st.session_state.bibliotheque))
                sauver(NOM_A_LIRE, propre(st.session_state.a_lire))
                sauver(NOM_IDEES, propre(st.session_state.idees))
                sauver(NOM_PRETS, propre(st.session_state.prets))
            else:
                st.session_state.bibliotheque = [
                    normaliser_livre(l) for l in contenu
                ]
                sauver_avec_backup(NOM_BIBLIOTHEQUE, propre(st.session_state.bibliotheque))
            st.success("Restauration terminée.")
            st.rerun()

    st.write("### Sauvegardes automatiques")
    anciennes = sorted(DOSSIER_SAUVEGARDES.glob("bibliotheque_*.json"), reverse=True)
    st.caption(
        f"{len(anciennes)} sauvegarde(s) horodatée(s) dans le dossier"
        f" « sauvegardes » (les {NB_SAUVEGARDES_CONSERVEES} plus récentes sont conservées)."
    )


def page_export():
    st.subheader("🖨️ Liste imprimable")

    portee = st.radio(
        "Que voulez-vous imprimer ?",
        ["Toute la bibliothèque", "Certains auteurs", "Certains genres"],
        horizontal=True,
    )

    livres = st.session_state.bibliotheque
    titre_document = "Ma Bibliothèque"
    if portee == "Certains auteurs":
        selection = st.multiselect("Auteurs", auteurs_connus())
        st.caption(
            "💡 Pratique à emporter en librairie : la liste montre ce que vous "
            "possédez déjà de ces auteurs, pour éviter les doublons."
        )
        if selection:
            livres = [l for l in livres if l["Auteur"] in selection]
            titre_document = "Ma Bibliothèque — " + ", ".join(selection)
    elif portee == "Certains genres":
        selection = st.multiselect("Genres", categories_connues())
        if selection:
            livres = [l for l in livres if l["Catégorie"] in selection]
            titre_document = "Ma Bibliothèque — " + ", ".join(selection)

    if not livres:
        st.info("Aucun livre dans la sélection.")
        return

    grouper_par = st.radio(
        "Regrouper par",
        ["genre", "auteur"],
        horizontal=True,
    )

    st.caption(f"{len(livres)} livre(s) dans la sélection.")

    groupes = grouper_livres(livres, grouper_par)
    for groupe in sorted(groupes, key=str.lower):
        with st.expander(f"{groupe} ({len(groupes[groupe])})"):
            for livre in tri_livres(groupes[groupe]):
                st.markdown(ligne_groupee(livre, grouper_par).strip())

    col1, col2 = st.columns(2)
    if FPDF_DISPONIBLE:
        pdf = generer_pdf(livres, titre_document, grouper_par)
        col1.download_button(
            "📄 Télécharger en PDF", pdf,
            f"{titre_document.lower().replace(' ', '_')}_{AUJOURDHUI}.pdf",
            "application/pdf",
        )
    else:
        col1.caption("Installez fpdf2 pour l'export PDF : pip install fpdf2")
    html = generer_html(livres, titre_document, grouper_par)
    col2.download_button(
        "🌐 Télécharger en HTML (imprimable)", html,
        f"bibliotheque_{AUJOURDHUI}.html", "text/html",
    )


# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------
st.set_page_config(page_title="Ma Bibliothèque", page_icon="📚", layout="wide")

charger_donnees()

PAGES = {
    "🏠 Accueil": page_accueil,
    "📚 Bibliothèque": page_bibliotheque,
    "📖 À lire": page_a_lire,
    "💡 Idées de lecture": page_idees,
    "🤝 Prêts": page_prets,
    "💾 Sauvegarde": page_sauvegarde,
    "🖨️ Export imprimable": page_export,
}

page = st.sidebar.radio("Menu", list(PAGES), label_visibility="collapsed")
st.sidebar.caption(f"📚 {len(st.session_state.bibliotheque)} livres · "
                   f"📖 {len(st.session_state.a_lire)} à lire · "
                   f"🤝 {len(st.session_state.prets)} prêts")

PAGES[page]()
