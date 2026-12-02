from datetime import date, datetime
import calendar
import urllib.request
import json
from math import ceil
from rich import box
from rich.console import Console
from rich.table import Table
import streamlit as st

st.set_page_config(
    page_title="Calculateur d'Amortissements - Fabrice CONCHOU ",
    page_icon="📊",
    layout="wide",
)


console = Console(record=True)

# CALCUL DU MODEDEGRESSIF
def degressif(vo, date_acquisition, date_mise_en_service, duree, date_cloture):
    if vo <= 0:
        raise ValueError("La valeur d'origine doit être positive.")
    if duree <= 0:
        raise ValueError("La durée doit être positive.")
    if date_mise_en_service < date_acquisition:
        raise ValueError("La mise en service ne peut pas précéder l'acquisition.")
    base = vo
    tableau_degressif = {}
    date_debut = date_acquisition
    duree_amort = duree
    taux_lineaire = 100 / duree_amort
    if duree <= 2:
        raise ValueError("La durée doit être au minimum de 3 ans pour amortir en dégressif")
    if duree <= 4:
        coef_degressif = 1.25
    elif duree <= 6:
        coef_degressif = 1.75
    else:
        coef_degressif = 2.25

    taux_degressif = taux_lineaire*coef_degressif
    print(taux_degressif)
    

    
    
    def date_de_cloture(annee):
        dernier_jour = calendar.monthrange(annee, date_cloture.month)[1]
        jour = min(date_cloture.day, dernier_jour)
        return datetime(annee, date_cloture.month, jour).date()
    
    date_fin_annee = date_de_cloture(date_debut.year)
    if date_fin_annee < date_debut:
        date_fin_annee = date_de_cloture(date_debut.year + 1)
    
    duree_prem_annee = (
        (date_fin_annee.year - date_debut.year) * 12
        + date_fin_annee.month
        - date_debut.month
        + 1
    )
    print(
        f"La base à amortir est de {base} ; le début sera le "
        f"{date_debut.strftime('%d/%m/%Y')} et la durée sera de "
        f"{duree_amort:g} ans pour un taux de {taux_degressif:.2f} %"
    )
    
    annee = date_fin_annee.year
    amort_initial = base * taux_degressif/100 * duree_prem_annee / 12
    reste_a_amortir = base - amort_initial
    tableau_degressif[annee] = {
        "base": base,
        "amortissement": amort_initial,
        "reste_a_amortir": reste_a_amortir,
    }
    annee += 1
    duree_amort -= 1
    
    while reste_a_amortir > 1e-9 and duree_amort > 0:
        if taux_degressif > (100/duree_amort):
            print(f"taux degressif {taux_degressif} > taux lineaire {100/(duree_amort)}")
            amortissement = reste_a_amortir * taux_degressif/100
            reste_a_amortir = reste_a_amortir - amortissement
            duree_amort -= 1
        else:
            taux_degressif = 100/(duree_amort)
            amortissement = reste_a_amortir*taux_degressif/100
            reste_a_amortir = reste_a_amortir - amortissement
            duree_amort -= 1
        
        if reste_a_amortir <= 1e-9:
            reste_a_amortir = 0.0
        tableau_degressif[annee] = {
            "base": base,
            "amortissement": amortissement,
            "reste_a_amortir": reste_a_amortir,
        }
        annee += 1
    
    return tableau_degressif

# CALCUL DU MODE LINEAIRE
def lineaire(vo, date_acquisition, date_mise_en_service, duree, date_cloture):
    if vo <= 0:
        raise ValueError("La valeur d'origine doit être positive.")
    if duree <= 0:
        raise ValueError("La durée doit être positive.")
    if date_mise_en_service < date_acquisition:
        raise ValueError("La mise en service ne peut pas précéder l'acquisition.")
    base = vo
    tableau_lineaire = {}
    date_debut = date_mise_en_service
    duree_amort = duree
    taux_lineaire = 100 / duree_amort
    amort_normal = base / duree_amort

    def date_de_cloture(annee):
        dernier_jour = calendar.monthrange(annee, date_cloture.month)[1]
        jour = min(date_cloture.day, dernier_jour)
        return datetime(annee, date_cloture.month, jour).date()

    date_fin_annee = date_de_cloture(date_debut.year)
    if date_fin_annee < date_debut:
        date_fin_annee = date_de_cloture(date_debut.year + 1)

    duree_prem_annee = (date_fin_annee - date_debut).days + 1
    print(
        f"La base à amortir est de {base} ; le début sera le "
        f"{date_debut.strftime('%d/%m/%Y')} et la durée sera de "
        f"{duree_amort:g} ans pour un taux de {taux_lineaire:.2f} %"
    )

    annee = date_fin_annee.year
    amort_initial = min(
        amort_normal,
        amort_normal * duree_prem_annee / 365,
    )
    reste_a_amortir = base - amort_initial
    tableau_lineaire[annee] = {
        "base": base,
        "amortissement": amort_initial,
        "reste_a_amortir": reste_a_amortir,
    }
    annee += 1

    while reste_a_amortir > 1e-9:
        amortissement = min(amort_normal, reste_a_amortir)
        reste_a_amortir -= amortissement
        if reste_a_amortir <= 1e-9:
            reste_a_amortir = 0.0
        tableau_lineaire[annee] = {
            "base": base,
            "amortissement": amortissement,
            "reste_a_amortir": reste_a_amortir,
        }
        annee += 1

    return tableau_lineaire

# CALCUL DU MODE UNITE D'OEUVRES
def unites_oeuvres(vo, date_acquisition, date_mise_en_service, duree, date_cloture):
    if vo <= 0:
        raise ValueError("La valeur d'origine doit être positive.")
    if duree <= 0:
        raise ValueError("La durée doit être positive.")
    if date_mise_en_service < date_acquisition:
        raise ValueError("La mise en service ne peut pas précéder l'acquisition.")
    base = vo
    reste_a_amortir = base
    tableau_uo = {}
    date_debut = date_acquisition
    duree_amort = duree
    total_uo = 0
    uo_par_annee = {}
    for annee in range(date_debut.year, date_debut.year + duree_amort):
        uo = st.number_input(f"Veuillez saisir le nombre d'unités d'oeuvres pour l'année {annee} : ", min_value=0, step=1)
        if uo < 0:
            st.error("Erreur : le nombre d'unités d'oeuvres doit être positif.")
            return None
        uo_par_annee[annee] = uo
        total_uo += uo
    tableau_uo = {}
    for annee, uo in uo_par_annee.items():
        amortissement = (uo / total_uo) * base if total_uo > 0 else 0
        reste_a_amortir = reste_a_amortir - amortissement
        tableau_uo[annee] = {
            "base": base,
            "amortissement": amortissement,
            "reste_a_amortir": reste_a_amortir,
        }
    return tableau_uo

  


# TEST SAISIE VO
def test_valeur(vo):
    """Convertit une saisie en nombre positif ou affiche une erreur."""
    try:
        valeur = float(vo)
    except (TypeError, ValueError):
        print("Erreur : veuillez saisir une valeur numerique.")
        return None

    if valeur <= 0:
        print("Erreur : la valeur doit etre positive.")
        return None

    return valeur


# TEST SAISIE DATE
def test_date(saisie_date):
    if isinstance(saisie_date, datetime):
        return saisie_date.date()
    if isinstance(saisie_date, date):
        return saisie_date
    if not isinstance(saisie_date, str):
        return None
    try:
        return datetime.strptime(saisie_date.strip(), "%d/%m/%Y").date()
    except ValueError:
        print("Erreur : veuillez saisir une date valide au format JJ/MM/AAAA.")
        return None


# TEST SAISIE MODE
def test_saisie_mode(saisie_mode):
    try:
        saisie = saisie_mode.strip().upper()
        if saisie in ("1", "2", "3", "4", "5"):
            return saisie
        print("Erreur de saisie du mode cela ne peut être que 1, 2, 3, 4 ou 5")
        return None
    except (AttributeError, TypeError):
        print("Erreur de saisie du mode cela ne peut être que 1, 2, 3, 4 ou 5")
        return None


# TEST SAISIE DUREE
def test_duree(saisie_duree):
    duree = test_valeur(saisie_duree)
    if duree is not None and not duree.is_integer():
        print("Erreur : la duree doit etre un nombre entier d'annees.")
        return None
    return int(duree) if duree is not None else None


# DEFINITION TABLEAU IMPRESSION
def exporter_tableau(table,nom_fichier):
    console.print(table)
    nom_fichier_transfert = nom_fichier
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Export PDF/JPEG indisponible : Pillow n'est pas installe.")
        return

    headers = [str(column.header) for column in table.columns]
    rows = [
        [str(column._cells[row_index]) for column in table.columns]
        for row_index in range(len(table.rows))
    ]
    from rich.text import Text

    title = Text.from_markup(str(table.title or "")).plain

    font_candidates = (
        (
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "DejaVuSans-Bold.ttf",
        ),
        (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "DejaVuSans.ttf",
        ),
    )

    def load_font(candidates, size):
        for candidate in candidates:
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
        return ImageFont.load_default()

    title_font = load_font(font_candidates[0], 32)
    header_font = load_font(font_candidates[0], 26)
    cell_font = load_font(font_candidates[1], 24)

    margin = 45
    row_height = 60
    padding = 24
    minimum_widths = (150, 190, 170)

    def text_width(font, text):
        return font.getlength(str(text))

    def wrap_text(text, font, max_width):
        lines = []
        for paragraph in str(text).splitlines() or [""]:
            line = ""
            for word in paragraph.split():
                if text_width(font, word) > max_width:
                    if line:
                        lines.append(line)
                        line = ""
                    fragment = ""
                    for character in word:
                        if fragment and text_width(font, fragment + character) > max_width:
                            lines.append(fragment)
                            fragment = character
                        else:
                            fragment += character
                    line = fragment
                else:
                    candidate = f"{line} {word}".strip()
                    if line and text_width(font, candidate) > max_width:
                        lines.append(line)
                        line = word
                    else:
                        line = candidate
            lines.append(line)
        return lines

    column_widths = []
    for index, header in enumerate(headers):
        cell_values = [row[index] for row in rows]
        width = max((text_width(cell_font, value) for value in cell_values), default=0)
        longest_header_word = max(
            (text_width(header_font, word) for word in header.split()),
            default=0,
        )
        width = max(width, longest_header_word)
        minimum_width = (
            minimum_widths[index] if index < len(minimum_widths) else 0
        )
        column_widths.append(ceil(max(width + 2 * padding, minimum_width)))

    title_line_width = max(
        (text_width(title_font, line) for line in title.splitlines()),
        default=0,
    )
    required_table_width = ceil(title_line_width + 2 * padding)
    extra_width = max(0, required_table_width - sum(column_widths))
    if extra_width and column_widths:
        width_per_column, remaining_width = divmod(extra_width, len(column_widths))
        column_widths = [
            width + width_per_column + int(index < remaining_width)
            for index, width in enumerate(column_widths)
        ]

    table_width = sum(column_widths)
    header_lines = [
        wrap_text(header, header_font, max(1, width - 2 * padding))
        for header, width in zip(headers, column_widths)
    ]
    header_line_height = header_font.getbbox("Ag")[3] + 4
    header_height = max(
        68,
        max((len(lines) for lines in header_lines), default=1) * header_line_height + 20,
    )
    title_lines = wrap_text(title, title_font, max(1, table_width - 2 * padding))
    title_line_height = title_font.getbbox("Ag")[3] + 6
    title_height = max(76, len(title_lines) * title_line_height + 12)
    table_height = header_height + row_height * len(rows)
    image_width = table_width + 2 * margin
    image_height = title_height + table_height + 2 * margin

    image = Image.new("RGB", (image_width, image_height), "white")
    draw = ImageDraw.Draw(image)

    for index, line in enumerate(title_lines):
        draw.text(
            (image_width / 2, margin + index * title_line_height),
            line,
            fill="#17324d",
            font=title_font,
            anchor="mt",
        )

    table_left = margin
    table_top = margin + title_height
    table_right = table_left + table_width
    table_bottom = table_top + table_height

    cyan = "#0f91a8"
    pale_cyan = "#dff4f7"
    grid = "#17324d"

    draw.rounded_rectangle(
        (table_left, table_top, table_right, table_bottom),
        radius=12,
        fill="white",
        outline=grid,
        width=3,
    )
    draw.rectangle(
        (table_left, table_top, table_right, table_top + header_height),
        fill=pale_cyan,
        outline=grid,
        width=2,
    )

    x = table_left
    for index, (lines, width) in enumerate(zip(header_lines, column_widths)):
        if index:
            draw.line((x, table_top, x, table_bottom), fill=grid, width=2)
        draw.multiline_text(
            (x + width / 2, table_top + header_height / 2),
            "\n".join(lines),
            fill=cyan,
            font=header_font,
            anchor="mm",
            align="center",
            spacing=4,
        )
        x += width

    for row_index, row in enumerate(rows):
        y = table_top + header_height + row_index * row_height
        if row_index:
            draw.line(
                (table_left, y, table_right, y),
                fill="#a6bac4",
                width=1,
            )
        x = table_left
        for index, (value, width) in enumerate(zip(row, column_widths)):
            if index:
                draw.line((x, y, x, y + row_height), fill="#a6bac4", width=1)
            if index == 0:
                draw.text(
                    (x + padding, y + row_height / 2),
                    value,
                    fill="#17324d",
                    font=cell_font,
                    anchor="lm",
                )
            else:
                draw.text(
                    (x + width - padding, y + row_height / 2),
                    value,
                    fill="#17324d",
                    font=cell_font,
                    anchor="rm",
                )
            x += width

    try:
        image.save(f"{nom_fichier_transfert}.jpg", "JPEG", quality=95)
        image.save(f"{nom_fichier_transfert}.pdf", "PDF", resolution=150)

        st.image(image)
        with open(f"{nom_fichier_transfert}.jpg", "rb") as f:
            st.download_button(
                "Télécharger le tableau (JPG)",
                f,
                file_name=f"{nom_fichier_transfert}.jpg",
            )
        with open(f"{nom_fichier_transfert}.pdf", "rb") as f:
            st.download_button(
                "Télécharger le tableau (PDF)",
                f,
                file_name=f"{nom_fichier_transfert}.pdf",
            )
        import csv
        import io

        buffer_csv = io.StringIO()
        writer = csv.writer(buffer_csv, delimiter=";")
        writer.writerow([str(col.header) for col in table.columns])
        for row_idx in range(len(table.rows)):
            writer.writerow(
                [
                    str(col._cells[row_idx]).replace(" €", "")
                    for col in table.columns
                ]
            )

        st.download_button(
            label="📊 Télécharger en Excel (.CSV)",
            data=buffer_csv.getvalue().encode("utf-8-sig"),
            file_name=f"{nom_fichier_transfert}.csv",
            mime="text/csv",
        )

        print(f"Exports crees : {nom_fichier_transfert}.jpg et {nom_fichier_transfert}.pdf")
    except (OSError, ValueError) as erreur:
        print(f"Impossible de creer les exports : {erreur}")



# MENU PRINCIPAL
if __name__ == "__main__":

    col_titre, col_reset = st.columns([5, 1])
    with col_titre:
        st.title("📊 Calculateur de Plan d'Amortissement")
    with col_reset:
        st.write("")
        if st.button("🔄 Réinitialiser"):
            st.session_state["vo"] = 0.0
            st.session_state["mode"] = "1"
            st.session_state["duree"] = 5
            st.session_state["date_acq"] = date.today()
            st.session_state["date_mes"] = date.today()
            st.session_state["date_clot"] = date.today()
            for cle in list(st.session_state.keys()):
                if str(cle).startswith("uo_"):
                    del st.session_state[cle]
            st.rerun()

    st.caption(
        "Calculez et exportez vos tableaux d'amortissement comptable et fiscal"
        " (JPG / PDF / Excel)."
    )
    
    with st.expander("ℹ️ Aide sur les méthodes d'amortissement"):
      st.markdown("""
        - **1 - Linéaire** : Répartition égale sur la durée d'utilisation à partir de la date de mise en service.
        - **2 - Dégressif** : Amortissement accéléré (coefficients fiscaux 1,25 ; 1,75 ou 2,25) à partir du 1er jour du mois d'acquisition (durée min. 3 ans).
        - **3 - Dérogatoire (Linéaire - Dégressif)** : Compare l'amortissement comptable linéaire et l'amortissement fiscal dégressif (dotations et reprises).
        - **4 - Unités d'œuvres** : Répartition selon l'utilisation réelle prévue chaque année.
        - **5 - Dérogatoire (UO - Dégressif)** : Compare l'amortissement en unités d'œuvres et l'amortissement fiscal dégressif.
        """)
    
      st.caption(
          "Calculez et exportez vos tableaux d'amortissement comptable et fiscal"
          " (JPG / PDF)."
      )
    
    
    col1, col2 = st.columns(2)
    
    with col1:
        saisie_vo = st.number_input(
            "Valeur d'origine du bien à amortir (€) :",
            min_value=0.0,
            value=0.0,
            step=0.1,
            key="vo",
        )
        libelles_modes = {
            "1": "Linéaire",
            "2": "Dégressif",
            "3": "Dérogatoire (Linéaire-Dégressif)",
            "4": "Unités d'oeuvres",
            "5": "Dérogatoire (UO-Dégressif)",
        }
        saisie_mode_amortissement = st.selectbox(
            "Mode d'amortissement :",
            options=tuple(libelles_modes),
            format_func=lambda mode: f"{mode} - {libelles_modes[mode]}",
            key="mode",
        )
        saisie_duree = st.number_input(
            "Durée d'utilisation (en nombre d'années) :",
            min_value=1,
            value=5,
            step=1,
            key="duree",
        )
    with col2:
        saisie_date_acquisition = st.date_input(
            "Date d'acquisition :",
            format="DD/MM/YYYY",
            key="date_acq",
        )
        date_acquisition = test_date(saisie_date_acquisition)
    
        saisie_date_mise_en_service = st.date_input(
            "Date de mise en service :",
            value=date_acquisition,
            min_value=date_acquisition,
            format="DD/MM/YYYY",
            key="date_mes",
        )
        saisie_date_cloture = st.date_input(
            "Date de clôture :",
            format="DD/MM/YYYY",
            key="date_clo",
        )

    # --- VOS VALIDATIONS CONSERVÉES À L'IDENTIQUE ---
    vo = test_valeur(saisie_vo)
    if vo is None:
        st.error("La valeur d'origine doit être supérieure à zéro.")
        st.stop()

    date_mise_en_service = test_date(saisie_date_mise_en_service)
    if date_mise_en_service < date_acquisition:
        st.error("La mise en service ne peut pas précéder la date d'acquisition.")
        st.stop()

    date_cloture = test_date(saisie_date_cloture)
    mode_amortissement = test_saisie_mode(saisie_mode_amortissement)
    duree = test_duree(saisie_duree)

    if mode_amortissement in ("2", "3", "5") and duree < 3:
        st.error(
            "La durée doit être d'au moins 3 ans pour les modes dégressif "
            "et dérogatoire."
        )
        st.stop()

    
    
    st.success(f"Durée valide : {duree}")
    
    
    # CHOIX MODE AMORTISSEMENT 
    match mode_amortissement:
    # AMORTISSEMENT DEGRESSIF
        case "2":
            print(f"Tableau amortissement Dégressif ")
            tableau_degressif = degressif(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
           
            for annee, details in tableau_degressif.items():
                print(
                    f"Année : {annee} -> Amortissement : "
                    f"{details['amortissement']:.2f} € -> Reste à amortir : "
                    f"{details['reste_a_amortir']:.2f} €"
            )
            table = Table(
                title=(
                    "[bold cyan]Tableau d'amortissement dégressif\n"
                    f"[red]Base à amortir : {vo} Date achat : {date_acquisition.strftime('%d/%m/%Y')}\n"
                    f"Date Mise en service : {date_mise_en_service.strftime('%d/%m/%Y')} Durée : {duree}[/red]"
            ),
            box=box.ROUNDED,
            border_style="cyan",
            )
            table.add_column("Année", style="bold yellow")
            table.add_column("Base", style="green", justify="right")
            table.add_column("Annuité", style="green", justify="right")
            table.add_column("VNC", style="green", justify="right") 
            for annee, details in tableau_degressif.items():
                table.add_row(
                    str(annee),
                    f"{details['base']:.2f} €",
                    f"{details['amortissement']:.2f} €",
                    f"{details['reste_a_amortir']:.2f} €",
            )
            nom_tableau = "Tableau d'amortissement dégressif"
            exporter_tableau(table, nom_tableau)
        
        # AMORTISSEMENT LINEAIRE    
        case "1":
            print(f"Tableau amortissement Linéaire ")
            tableau_lineaire = lineaire(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
            for annee, details in tableau_lineaire.items():
                print(
                    f"Année : {annee} -> Amortissement : "
                    f"{details['amortissement']:.2f} € -> Reste à amortir : "
                    f"{details['reste_a_amortir']:.2f} €"
                )
            table = Table(
                title=(
                    "[bold cyan]Tableau d'amortissement linéaire\n"
                    f"[red]Base à amortir : {vo} Date achat : {date_acquisition.strftime('%d/%m/%Y')}\n"
                    f"Date Mise en service : {date_mise_en_service.strftime('%d/%m/%Y')} Durée : {duree}[/red]"
                ),
                box=box.ROUNDED,
                border_style="cyan",
            )
            table.add_column("Année", style="bold yellow")
            table.add_column("Base", style="green", justify="right")
            table.add_column("Annuité", style="green", justify="right")
            table.add_column("VNC", style="green", justify="right") 
            for annee, details in tableau_lineaire.items():
                table.add_row(
                    str(annee),
                    f"{details['base']:.2f} €",
                    f"{details['amortissement']:.2f} €",
                    f"{details['reste_a_amortir']:.2f} €",
                )
            nom_tableau = "Tableau d'amortissement linéaire"
            exporter_tableau(table, nom_tableau)
        
        
        # AMORTISSEMENT DEROGATOIRE (LINEAIRE + DEGRESSIF)
        case "3":
            print("Tableau amortissement linéaire - dérogatoire")
            tableau_lineaire = lineaire(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
            tableau_degressif = degressif(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
        
            table = Table(
                title=(
                    "[bold cyan]Tableau d'amortissement Linéaire - Dérogatoire\n"
                    f"[red]Base à amortir : {vo} Date achat : {date_acquisition.strftime('%d/%m/%Y')}\n"
                    f"Date Mise en service : {date_mise_en_service.strftime('%d/%m/%Y')} Durée : {duree}[/red]"
                ),
                box=box.ROUNDED,
                border_style="cyan",
            )
            table.add_column("Année", style="bold yellow")
            table.add_column("Amortissement linéaire", style="green", justify="right")
            table.add_column("Amortissement dégressif", style="green", justify="right")
            table.add_column("Dotation dérogatoire", style="green", justify="right")
            table.add_column("Reprise dérogatoire", style="green", justify="right")
            table.add_column("Solde dérogatoire", style="green", justify="right")
        
            solde_derogatoire = 0.0
            annees = sorted(set(tableau_lineaire) | set(tableau_degressif))
            for annee in annees:
                amortissement_lineaire = tableau_lineaire.get(annee, {}).get(
                    "amortissement", 0.0
                )
                amortissement_degressif = tableau_degressif.get(annee, {}).get(
                    "amortissement", 0.0
                )
                difference = amortissement_degressif - amortissement_lineaire
                dotation = max(difference, 0.0)
                reprise = max(-difference, 0.0)
                solde_derogatoire += difference
        
                table.add_row(
                    str(annee),
                    f"{amortissement_lineaire:.2f} €",
                    f"{amortissement_degressif:.2f} €",
                    f"{dotation:.2f} €",
                    f"{reprise:.2f} €",
                    f"{solde_derogatoire:.2f} €",
                )
            nom_tableau = "Tableau d'amortissement Linéaire - Dérogatoire"
            exporter_tableau(table, nom_tableau)
        
        case "4":
            print("Tableau amortissement Unités d'oeuvres")
            tableau_uo = unites_oeuvres(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
            if tableau_uo is not None:
                for annee, details in tableau_uo.items():
                    print(
                        f"Année : {annee} -> Amortissement : "
                        f"{details['amortissement']:.2f} € -> Reste à amortir : "
                        f"{details['reste_a_amortir']:.2f} €"
                    )
                table = Table(
                    title=(
                        "[bold cyan]Tableau d'amortissement unités d'oeuvres\n"
                        f"[red]Base à amortir : {vo} Date achat : {date_acquisition.strftime('%d/%m/%Y')}\n"
                        f"Date Mise en service : {date_mise_en_service.strftime('%d/%m/%Y')} Durée : {duree}[/red]"
                    ),
                    box=box.ROUNDED,
                    border_style="cyan",
                )
                table.add_column("Année", style="bold yellow")
                table.add_column("Base", style="green", justify="right")
                table.add_column("Annuité", style="green", justify="right")
                table.add_column("VNC", style="green", justify="right") 
                for annee, details in tableau_uo.items():
                    table.add_row(
                        str(annee),
                        f"{details['base']:.2f} €",
                        f"{details['amortissement']:.2f} €",
                        f"{details['reste_a_amortir']:.2f} €",
                    )
                nom_tableau = "Tableau d'amortissement unités d'oeuvres"
                exporter_tableau(table, nom_tableau)
        
        case "5":
            print("Tableau amortissement dérogatoire (UO-Dégressif)")
            tableau_uo = unites_oeuvres(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
            tableau_degressif = degressif(
                vo, date_acquisition, date_mise_en_service, duree, date_cloture
            )
        
            table = Table(
                title=(
                    "[bold cyan]Tableau d'amortissement UO - Dérogatoire\n"
                    f"[red]Base à amortir : {vo} Date achat : {date_acquisition.strftime('%d/%m/%Y')}\n"
                    f"Date Mise en service : {date_mise_en_service.strftime('%d/%m/%Y')} Durée : {duree}[/red]"
                ),
                box=box.ROUNDED,
                border_style="cyan",
            )
            table.add_column("Année", style="bold yellow")
            table.add_column("Amortissement Unités d'oeuvres", style="green", justify="right")
            table.add_column("Amortissement dégressif", style="green", justify="right")
            table.add_column("Dotation dérogatoire", style="green", justify="right")
            table.add_column("Reprise dérogatoire", style="green", justify="right")
            table.add_column("Solde dérogatoire", style="green", justify="right")
        
            solde_derogatoire = 0.0
            annees = sorted(set(tableau_uo) | set(tableau_degressif))
            for annee in annees:
                amortissement_uo = tableau_uo.get(annee, {}).get(
                    "amortissement", 0.0
                )
                amortissement_degressif = tableau_degressif.get(annee, {}).get(
                    "amortissement", 0.0
                )
                difference = amortissement_degressif - amortissement_uo
                dotation = max(difference, 0.0)
                reprise = max(-difference, 0.0)
                solde_derogatoire += difference
        
                table.add_row(
                    str(annee),
                    f"{amortissement_uo:.2f} €",
                    f"{amortissement_degressif:.2f} €",
                    f"{dotation:.2f} €",
                    f"{reprise:.2f} €",
                    f"{solde_derogatoire:.2f} €",
                )
            nom_tableau = "Tableau d'amortissement UO-Dérogatoire"
            exporter_tableau(table, nom_tableau)

    
    if "visite_comptee" not in st.session_state:
            st.session_state["visite_comptee"] = True
            try:
                url = "https://counterapi.dev"
                req = urllib.request.urlopen(url, timeout=2)
                data = json.loads(req.read().decode())
                st.session_state["nb_visites"] = data.get("count", 1)
            except Exception:
                st.session_state["nb_visites"] = None
    
    st.divider()
    nb = st.session_state.get("nb_visites")
    texte_compteur = f" • 👁️ {nb} utilisations" if nb else ""
    st.caption(
        f"© 2026 Fabrice CONCHOU — Calculateur d'amortissements comptables et fiscaux.{texte_compteur}"
    )
