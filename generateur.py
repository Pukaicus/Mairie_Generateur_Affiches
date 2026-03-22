import requests
import os
import sys
import datetime
import time
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
import textwrap

# --- CONFIGURATION ---
LOG_FILE = "erreurs.log"
DOSSIER_SORTIE = "resultats_affiches"
TEMP_FILE = "temp_base.png"
FICHIER_XML = "evenements.xml"
API_URL = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"

# On garde en mémoire les IDs déjà faits pour ne pas boucler dessus
ids_deja_traites = set()

def ecrire_log(message):
    """Enregistre les messages et erreurs dans un fichier log avec la date."""
    horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{horodatage}] {message}\n")

def charger_token():
    if os.path.exists("token.txt"):
        with open("token.txt", "r") as f:
            return f.read().strip()
    return "TON_TOKEN_PAR_DEFAUT"

TOKEN_HF = charger_token()
headers = {"Authorization": f"Bearer {TOKEN_HF}"}

if not os.path.exists(DOSSIER_SORTIE):
    os.makedirs(DOSSIER_SORTIE)

def recuperer_evenement_xml(id_recherche):
    """Cherche l'ID dans le XML avec une comparaison stricte."""
    if not os.path.exists(FICHIER_XML):
        ecrire_log(f"ERREUR : Fichier {FICHIER_XML} introuvable.")
        return None
    try:
        tree = ET.parse(FICHIER_XML)
        root = tree.getroot()
        for eve in root.findall('evenement'):
            if str(eve.get('id')).strip() == str(id_recherche).strip():
                return {
                    "ID": id_recherche,
                    "ÉVÉNEMENT": eve.find('titre').text if eve.find('titre') is not None else "",
                    "DATE": eve.find('date').text if eve.find('date') is not None else "",
                    "HORAIRE": eve.find('horaire').text if eve.find('horaire') is not None else "",
                    "LIEU": eve.find('lieu').text if eve.find('lieu') is not None else "",
                    "INFOS_VISIBLE": eve.find('infos_visibles').text if eve.find('infos_visibles') is not None else "",
                    "DÉTAILS_POUR_IMAGE": eve.find('style_image').text if eve.find('style_image') is not None else ""
                }
    except Exception as e:
        ecrire_log(f"ERREUR LECTURE XML : {e}")
    return None

def calculer_et_dessiner_bloc_texte(draw, texte, font, y_base, couleur_fond, couleur_texte, max_width=900, align="center", padding=20):
    avg_char_w = draw.textlength("ABCabc", font=font) / 6
    nb_lettres_wrap = max(1, int(max_width / avg_char_w))
    lignes = textwrap.wrap(str(texte), width=nb_lettres_wrap)
    if not lignes: return y_base
    l_height = draw.textbbox((0,0), "Ay", font=font)[3]
    total_h = (len(lignes) * l_height) + ((len(lignes) - 1) * 10) + (2 * padding)
    w_bloc = max([draw.textlength(l, font=font) for l in lignes]) + (2 * padding)
    x_start = (1024 - w_bloc) / 2 if align == "center" else 50
    if couleur_fond[3] > 0:
        draw.rectangle([x_start, y_base, x_start + w_bloc, y_base + total_h], fill=couleur_fond)
    y_run = y_base + padding
    for ligne in lignes:
        w_l = draw.textlength(ligne, font=font)
        x_txt = x_start + padding if align == "left" else x_start + (w_bloc - w_l) / 2
        draw.text((x_txt, y_run), ligne, font=font, fill=couleur_texte)
        y_run += l_height + 10
    return y_base + total_h

def appliquer_mise_en_page(chemin_source, donnees, style_cible):
    img = Image.open(chemin_source).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0,0,0,0))
    draw_ov = ImageDraw.Draw(overlay)
    
    try:
        f_titre = ImageFont.truetype("arialbd.ttf", 80)
        f_moyen = ImageFont.truetype("arialbd.ttf", 45)
        f_corps = ImageFont.truetype("arial.ttf", 35)
        f_infos = ImageFont.truetype("arial.ttf", 26)
    except Exception:
        f_titre = f_moyen = f_corps = f_infos = ImageFont.load_default()

    t = str(donnees.get("ÉVÉNEMENT", "")).upper()
    d, h, l = donnees.get("DATE", ""), donnees.get("HORAIRE", ""), donnees.get("LIEU", "")
    iv = str(donnees.get("INFOS_VISIBLE", "")).upper()

    if style_cible == 1:
        c_b = (255, 255, 255, 245)
        calculer_et_dessiner_bloc_texte(draw_ov, t, f_titre, 40, c_b, (0,0,0), align="left")
        ImageDraw.Draw(img).rectangle([0, 680, 1024, 1024], fill=c_b)
        y = calculer_et_dessiner_bloc_texte(draw_ov, f"DATE : {d}\nHORAIRE : {h}\nLIEU : {l}", f_corps, 700, (0,0,0,0), (40,40,40), align="left")
        if iv: calculer_et_dessiner_bloc_texte(draw_ov, iv, f_moyen, y+10, (0,0,0,0), (180,0,0), align="left")
    elif style_cible == 2:
        calculer_et_dessiner_bloc_texte(draw_ov, t, f_titre, 40, (0, 51, 153, 240), (255,255,255))
        ImageDraw.Draw(img).rectangle([0, 750, 1024, 1024], fill=(255, 255, 255, 245))
        y_next = calculer_et_dessiner_bloc_texte(draw_ov, f"{d} à {h}\n{l}", f_infos, 760, (0,0,0,0), (0,0,0))
        if iv: calculer_et_dessiner_bloc_texte(draw_ov, iv, f_moyen, y_next + 5, (0,0,0,0), (0, 102, 204))
    elif style_cible == 3:
        y = calculer_et_dessiner_bloc_texte(draw_ov, t, f_titre, 40, (0, 51, 153, 220), (255, 255, 255))
        y = calculer_et_dessiner_bloc_texte(draw_ov, d, f_corps, y+40, (0,0,0,180), (255,255,255), max_width=700)
        y = calculer_et_dessiner_bloc_texte(draw_ov, f"HORAIRE : {h}", f_corps, y+15, (255,255,255,180), (0,0,0), max_width=500)
        y = calculer_et_dessiner_bloc_texte(draw_ov, l, f_corps, y+15, (0,0,0,180), (255,255,255), max_width=850)
        if iv: calculer_et_dessiner_bloc_texte(draw_ov, iv, f_moyen, 850, (255, 204, 0, 240), (0, 0, 0))

    filename = os.path.join(DOSSIER_SORTIE, f"{donnees['ID']}_image_{style_cible}.jpg")
    Image.alpha_composite(img, overlay).convert("RGB").save(filename)

def lancer_generation_par_id(id_mairie):
    """Fonction principale avec logs détaillés."""
    donnees = recuperer_evenement_xml(id_mairie)
    
    if not donnees:
        ecrire_log(f"ERREUR : ID {id_mairie} non trouvé dans le XML.")
        return False
    
    prompt = f"Professional vector illustration, {donnees['DÉTAILS_POUR_IMAGE']}, no text, 8k."
    try:
        res = requests.post(API_URL, headers=headers, json={"inputs": prompt}, timeout=120)
        if res.status_code == 200:
            with open(TEMP_FILE, 'wb') as f: f.write(res.content)
            for s in [1, 2, 3]:
                appliquer_mise_en_page(TEMP_FILE, donnees, s)
            if os.path.exists(TEMP_FILE): os.remove(TEMP_FILE)
            ecrire_log(f"SUCCÈS : Images générées pour l'événement '{donnees['ÉVÉNEMENT']}' (ID {id_mairie}).")
            return True
        elif res.status_code == 402:
            ecrire_log(f"ERREUR 402 : Quota épuisé pour ID {id_mairie}.")
            return False
        else:
            ecrire_log(f"ERREUR API ({res.status_code}) : {res.text}")
            return False
    except Exception as e:
        ecrire_log(f"ERREUR CRITIQUE : {e}")
        return False

# --- SURVEILLANCE AUTOMATIQUE ---
def surveiller_xml():
    """Vérifie le XML toutes les 10 secondes pour détecter un nouvel ID."""
    print("👀 SURVEILLANCE ACTIVEE - Ajoutez un événement dans le XML et enregistrez.")
    ecrire_log("Démarrage du script en mode surveillance automatique.")
    
    while True:
        try:
            if os.path.exists(FICHIER_XML):
                tree = ET.parse(FICHIER_XML)
                root = tree.getroot()
                for eve in root.findall('evenement'):
                    id_trouve = str(eve.get('id')).strip()
                    
                    if id_trouve not in ids_deja_traites:
                        image_finale = os.path.join(DOSSIER_SORTIE, f"{id_trouve}_image_1.jpg")
                        if not os.path.exists(image_finale):
                            print(f"🆕 Nouveau détecté ! Lancement de l'ID {id_trouve}")
                            lancer_generation_par_id(id_trouve)
                        
                        ids_deja_traites.add(id_trouve)
        except Exception as e:
            ecrire_log(f"ERREUR SURVEILLANCE : {e}")
            
        time.sleep(10)

# --- LOGIQUE DE LANCEMENT ---
if __name__ == "__main__":
    if len(sys.argv) > 1:
        lancer_generation_par_id(sys.argv[1])
    else:
        surveiller_xml()