
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_calendar import calendar


# =====================================================
# 1. CHEMINS DES FICHIERS
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DB_PATH = (
    PROJECT_ROOT
    / "data"
    / "appointments"
    / "appointments.db"
)

CATALOGUE_PATH = (
    PROJECT_ROOT
    / "data"
    / "exams"
    / "catalogue_examens.csv"
)


# =====================================================
# 2. CONFIGURATION STREAMLIT
# =====================================================

st.set_page_config(
    page_title="MedicalCallAgent | Agenda",
    page_icon="📅",
    layout="wide",
)

st.title("📅 MedicalCallAgent")

st.subheader(
    "Agenda des rendez-vous en imagerie médicale"
)

st.caption(
    "Prototype académique — données fictives"
)


# =====================================================
# 3. CHARGEMENT DES DONNEES
# =====================================================

def load_data(query):
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(query, connection)


if not DB_PATH.exists():
    st.error("Base de données SQLite introuvable.")
    st.stop()

if not CATALOGUE_PATH.exists():
    st.error("Catalogue des examens introuvable.")
    st.stop()


try:
    appointments = load_data("""
        SELECT
            a.appointment_id,
            a.patient_reference,
            a.exam_id,
            s.start_time,
            s.end_time
        FROM appointments AS a
        JOIN slots AS s
            ON a.slot_id = s.slot_id
        ORDER BY s.start_time
    """)

    slots = load_data("""
        SELECT
            slot_id,
            exam_id,
            start_time,
            end_time,
            status
        FROM slots
        ORDER BY start_time
    """)

    catalogue = pd.read_csv(CATALOGUE_PATH)

except (
    sqlite3.Error,
    pd.errors.DatabaseError,
    OSError,
    ValueError,
) as error:
    st.error(f"Erreur de chargement : {error}")
    st.stop()


# =====================================================
# 4. CORRESPONDANCE ID / NOM DES EXAMENS
# =====================================================

exam_names = dict(
    zip(
        catalogue["exam_id"],
        catalogue["exam_name"],
    )
)


def get_exam_name(exam_id):
    return exam_names.get(exam_id, exam_id)


# Ajouter les noms aux tableaux
appointments["exam_name"] = (
    appointments["exam_id"].map(get_exam_name)
)

slots["exam_name"] = (
    slots["exam_id"].map(get_exam_name)
)


# =====================================================
# 5. STATISTIQUES
# =====================================================

total_appointments = len(appointments)

available_slots = int(
    (slots["status"] == "available").sum()
)

booked_slots = int(
    (slots["status"] == "booked").sum()
)


col1, col2, col3 = st.columns(3)

col1.metric(
    "Rendez-vous enregistrés",
    total_appointments,
)

col2.metric(
    "Créneaux disponibles",
    available_slots,
)

col3.metric(
    "Créneaux réservés",
    booked_slots,
)


# =====================================================
# 6. BOUTON ACTUALISER
# =====================================================

if st.button(
    "🔄 Actualiser l'agenda",
    use_container_width=False,
):
    st.rerun()


# =====================================================
# 7. CALENDRIER VISUEL
# =====================================================

st.divider()

st.header("Calendrier des rendez-vous")


# Filtre par examen
exam_ids = sorted(
    slots["exam_id"]
    .dropna()
    .unique()
    .tolist()
)

selected_exam = st.selectbox(
    "Filtrer le calendrier par examen",
    options=["Tous les examens"] + exam_ids,
    format_func=lambda exam_id: (
        "Tous les examens"
        if exam_id == "Tous les examens"
        else get_exam_name(exam_id)
    ),
)


calendar_slots = slots.copy()
calendar_appointments = appointments.copy()


if selected_exam != "Tous les examens":

    calendar_slots = calendar_slots[
        calendar_slots["exam_id"] == selected_exam
    ]

    calendar_appointments = calendar_appointments[
        calendar_appointments["exam_id"]
        == selected_exam
    ]


# =====================================================
# 8. CREATION DES EVENEMENTS
# =====================================================

calendar_events = []


# Créneaux disponibles : VERT
for _, slot in calendar_slots.iterrows():

    if slot["status"] != "available":
        continue

    calendar_events.append({
        "id": f"slot_{slot['slot_id']}",
        "title": (
            f"Disponible - {slot['exam_name']}"
        ),
        "start": pd.to_datetime(
            slot["start_time"]
        ).isoformat(),
        "end": pd.to_datetime(
            slot["end_time"]
        ).isoformat(),
        "backgroundColor": "#16a34a",
        "borderColor": "#16a34a",
        "textColor": "#ffffff",
    })


# Rendez-vous confirmés : BLEU
for _, appointment in calendar_appointments.iterrows():

    calendar_events.append({
        "id": (
            f"appointment_"
            f"{appointment['appointment_id']}"
        ),
        "title": (
            f"Réservé - {appointment['exam_name']}"
        ),
        "start": pd.to_datetime(
            appointment["start_time"]
        ).isoformat(),
        "end": pd.to_datetime(
            appointment["end_time"]
        ).isoformat(),
        "backgroundColor": "#2563eb",
        "borderColor": "#2563eb",
        "textColor": "#ffffff",
    })


# =====================================================
# 9. CONFIGURATION DU CALENDRIER
# =====================================================

calendar_options = {
    "locale": "fr",
    "initialView": "timeGridWeek",
    "initialDate": "2026-11-19",
    "firstDay": 1,
    "headerToolbar": {
        "left": "prev,next today",
        "center": "title",
        "right": (
            "dayGridMonth,timeGridWeek,timeGridDay"
        ),
    },
    "slotMinTime": "08:00:00",
    "slotMaxTime": "19:00:00",
    "allDaySlot": False,
    "height": 650,
    "nowIndicator": True,
    "eventDisplay": "block",
    "editable": False,
}


st.markdown(
    "🟢 **Vert : Disponible**　 "
    "🔵 **Bleu : Réservé**"
)


selected_event = calendar(
    events=calendar_events,
    options=calendar_options,
    key="medical_appointments_calendar",
)


# =====================================================
# 10. DETAILS D'UN EVENEMENT
# =====================================================

if selected_event and selected_event.get("eventClick"):

    event_info = (
        selected_event["eventClick"]["event"]
    )

    st.info(
        "Événement sélectionné : "
        + event_info.get("title", "")
    )


# =====================================================
# 11. TABLEAU DES RENDEZ-VOUS CONFIRMES
# =====================================================

st.divider()

st.header("Rendez-vous confirmés")


if appointments.empty:

    st.info("Aucun rendez-vous enregistré.")

else:

    display_appointments = appointments.copy()

    display_appointments["Date"] = (
        pd.to_datetime(
            display_appointments["start_time"]
        ).dt.strftime("%d/%m/%Y")
    )

    display_appointments["Heure"] = (
        pd.to_datetime(
            display_appointments["start_time"]
        ).dt.strftime("%H:%M")
    )

    display_appointments = (
        display_appointments.rename(
            columns={
                "appointment_id": "N° rendez-vous",
                "patient_reference": "Référence patient",
                "exam_name": "Examen",
            }
        )
    )

    st.dataframe(
        display_appointments[
            [
                "N° rendez-vous",
                "Date",
                "Heure",
                "Examen",
                "Référence patient",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )


# =====================================================
# 12. TABLEAU DES DISPONIBILITES
# =====================================================

st.divider()

st.header("Disponibilité des créneaux")


status_filter = st.selectbox(
    "Afficher les créneaux",
    [
        "Tous",
        "Disponibles",
        "Réservés",
    ],
)


filtered_slots = slots.copy()


if status_filter == "Disponibles":

    filtered_slots = filtered_slots[
        filtered_slots["status"] == "available"
    ]

elif status_filter == "Réservés":

    filtered_slots = filtered_slots[
        filtered_slots["status"] == "booked"
    ]


# Formatage des dates
filtered_slots["Date"] = pd.to_datetime(
    filtered_slots["start_time"]
).dt.strftime("%d/%m/%Y")

filtered_slots["Début"] = pd.to_datetime(
    filtered_slots["start_time"]
).dt.strftime("%H:%M")

filtered_slots["Fin"] = pd.to_datetime(
    filtered_slots["end_time"]
).dt.strftime("%H:%M")


filtered_slots["Statut"] = (
    filtered_slots["status"].map({
        "available": "Disponible",
        "booked": "Réservé",
    }).fillna(filtered_slots["status"])
)


filtered_slots = filtered_slots.rename(
    columns={
        "slot_id": "N° créneau",
        "exam_name": "Examen",
    }
)


st.dataframe(
    filtered_slots[
        [
            "N° créneau",
            "Date",
            "Début",
            "Fin",
            "Examen",
            "Statut",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)


# =====================================================
# 13. INFORMATIONS
# =====================================================

st.divider()

