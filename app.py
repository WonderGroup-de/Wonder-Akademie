import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# --- KONFIGURATION & BRANDING ---
LOGO_URL = "https://raw.githubusercontent.com/WonderGroup-de/Wonder-Events-Verleih/main/1000070172.jpg"

def init_db():
    conn = sqlite3.connect('wonder_akademie.db', check_same_thread=False)
    c = conn.cursor()
    # Nutzer: Admin oder Mitarbeiter
    c.execute('CREATE TABLE IF NOT EXISTS users (user TEXT PRIMARY KEY, password TEXT, role TEXT)')
    # Die Schulungen
    c.execute('''CREATE TABLE IF NOT EXISTS courses 
                 (id INTEGER PRIMARY KEY, titel TEXT, kategorie TEXT, inhalt TEXT, video_url TEXT, frage TEXT, antwort TEXT)''')
    # Wer hat was wann bestanden
    c.execute('''CREATE TABLE IF NOT EXISTS certificates 
                 (user TEXT, course_id INTEGER, datum TEXT)''')
    
    # Standard-Admin anlegen
    c.execute('INSERT OR IGNORE INTO users VALUES ("admin", "WonderLernen2026!", "Admin")')
    conn.commit()
    return conn

db = init_db()

# --- LOGIN BEREICH ---
if 'auth' not in st.session_state: st.session_state.auth = False

if not st.session_state.auth:
    st.image(LOGO_URL, width=150)
    st.title("🎓 Wonder-Events Akademie")
    st.subheader("Mitarbeiter Login")
    
    with st.form("login"):
        u = st.text_input("Nutzername")
        p = st.text_input("Passwort", type="password")
        if st.form_submit_button("Anmelden"):
            res = db.execute("SELECT role FROM users WHERE user=? AND password=?", (u, p)).fetchone()
            if res:
                st.session_state.auth = True
                st.session_state.user = u
                st.session_state.role = res[0]
                st.rerun()
            else:
                st.error("Zugangsdaten falsch.")
    st.stop()

# --- NAVIGATION ---
st.sidebar.image(LOGO_URL)
st.sidebar.title(f"Hallo, {st.session_state.user}!")
page = st.sidebar.radio("Navigation", ["📚 Kurs-Katalog", "🏆 Meine Zertifikate", "⚙️ Admin-Verwaltung"])

# --- SEITE 1: KURS-KATALOG ---
if page == "📚 Kurs-Katalog":
    st.header("Verfügbare Schulungen")
    
    courses = pd.read_sql_query("SELECT * FROM courses", db)
    
    if courses.empty:
        st.info("Aktuell sind noch keine Schulungen online. Bitte den Admin um Freischaltung.")
    else:
        for _, c in courses.iterrows():
            # Prüfen ob bereits bestanden
            cert = db.execute("SELECT datum FROM certificates WHERE user=? AND course_id=?", (st.session_state.user, c['id'])).fetchone()
            
            with st.expander(f"{'✅' if cert else '📖'} {c['kategorie']}: {c['titel']}"):
                if c['video_url']:
                    st.video(c['video_url'])
                
                st.write("### Lerninhalt")
                st.write(c['inhalt'])
                
                if not cert:
                    st.divider()
                    st.subheader("Abschlussprüfung")
                    st.write(f"**Frage:** {c['frage']}")
                    ans = st.text_input("Deine Antwort:", key=f"ans_{c['id']}")
                    if st.button("Prüfung einreichen", key=f"btn_{c['id']}"):
                        if ans.lower() == c['antwort'].lower():
                            db.execute("INSERT INTO certificates VALUES (?,?,?)", (st.session_state.user, c['id'], datetime.now().strftime("%d.%m.%Y %H:%M")))
                            db.commit()
                            st.success("Herzlichen Glückwunsch! Du hast die Schulung bestanden.")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error("Leider nicht korrekt. Schau dir das Material nochmal an!")
                else:
                    st.success(f"Bestanden am {cert[0]}")

# --- SEITE 2: MEINE ZERTIFIKATE ---
elif page == "🏆 Meine Zertifikate":
    st.header("Deine Erfolge")
    certs = pd.read_sql_query('''SELECT courses.titel, courses.kategorie, certificates.datum 
                                 FROM certificates 
                                 JOIN courses ON certificates.course_id = courses.id 
                                 WHERE certificates.user = ?''', db, params=(st.session_state.user,))
    
    if certs.empty:
        st.warning("Du hast noch keine Zertifikate abgeschlossen.")
    else:
        st.table(certs)

# --- SEITE 3: ADMIN VERWALTUNG ---
elif page == "⚙️ Admin-Verwaltung":
    if st.session_state.role != "Admin":
        st.error("Zugriff verweigert.")
    else:
        tab1, tab2, tab3 = st.tabs(["➕ Kurs erstellen", "👥 Mitarbeiter", "📊 Auswertung"])
        
        with tab1:
            st.subheader("Neue Schulung anlegen")
            with st.form("new_course"):
                t = st.text_input("Titel")
                kat = st.selectbox("Kategorie", ["Lichttechnik", "Tontechnik", "Aufbau/Logistik", "Verhalten beim Kunden"])
                inh = st.text_area("Ausführlicher Text (Anleitung)")
                vid = st.text_input("YouTube Link")
                f = st.text_input("Prüfungsfrage")
                a = st.text_input("Richtige Antwort")
                if st.form_submit_button("Kurs speichern"):
                    db.execute("INSERT INTO courses (titel, kategorie, inhalt, video_url, frage, antwort) VALUES (?,?,?,?,?,?)", (t, kat, inh, vid, f, a))
                    db.commit()
                    st.success("Kurs online!")
        
        with tab2:
            st.subheader("Team-Zugänge")
            with st.form("new_user"):
                nu = st.text_input("Nutzername")
                np = st.text_input("Passwort")
                if st.form_submit_button("Mitarbeiter anlegen"):
                    db.execute("INSERT INTO users VALUES (?,?,'User')", (nu, np))
                    db.commit()
                    st.success(f"{nu} hinzugefügt.")
            st.dataframe(pd.read_sql_query("SELECT user, role FROM users", db))

        with tab3:
            st.subheader("Lernfortschritt Gesamt")
            all_certs = pd.read_sql_query('''SELECT user, COUNT(course_id) as bestandene_kurse 
                                             FROM certificates GROUP BY user''', db)
            st.bar_chart(all_certs.set_index('user'))
            st.dataframe(pd.read_sql_query('''SELECT certificates.user, courses.titel, certificates.datum 
                                              FROM certificates JOIN courses ON certificates.course_id = courses.id''', db))

st.sidebar.divider()
if st.sidebar.button("Abmelden"):
    st.session_state.auth = False
    st.rerun()
