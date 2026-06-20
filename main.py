
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, random, pandas as pd
from datetime import date, timedelta
import pyttsx3

DB="vocabulary.db"
engine=pyttsx3.init()

conn=sqlite3.connect(DB)
cur=conn.cursor()

cur.execute("""CREATE TABLE IF NOT EXISTS words(
id INTEGER PRIMARY KEY,
word TEXT UNIQUE,
meaning TEXT,
example TEXT,
band INTEGER,
learned INTEGER DEFAULT 0,
difficult INTEGER DEFAULT 0
)""")

cur.execute("""CREATE TABLE IF NOT EXISTS stats(
id INTEGER PRIMARY KEY CHECK(id=1),
streak INTEGER DEFAULT 0,
last_date TEXT,
score INTEGER DEFAULT 0
)""")
cur.execute("INSERT OR IGNORE INTO stats(id) VALUES(1)")
conn.commit()

def update_streak():
    today=date.today().isoformat()
    s,last=cur.execute("SELECT streak,last_date FROM stats WHERE id=1").fetchone()
    if last:
        d=date.fromisoformat(last)
        if date.today()==d+timedelta(days=1):
            s+=1
        elif date.today()!=d:
            s=1
    else:
        s=1
    cur.execute("UPDATE stats SET streak=?,last_date=? WHERE id=1",(s,today))
    conn.commit()

update_streak()

class App:
    def __init__(self,root):
        self.root=root
        self.dark=False
        root.title("IELTS Vocabulary Pro")
        root.geometry("800x600")

        self.word=tk.Label(root,font=("Arial",24,"bold"))
        self.word.pack(pady=10)

        self.meaning=tk.Label(root,font=("Arial",14))
        self.meaning.pack()

        self.example=tk.Label(root,wraplength=700)
        self.example.pack(pady=10)

        top=tk.Frame(root); top.pack()

        ttk.Button(top,text="Next",command=self.next_word).grid(row=0,column=0)
        ttk.Button(top,text="Show",command=self.show).grid(row=0,column=1)
        ttk.Button(top,text="🔊",command=self.speak).grid(row=0,column=2)
        ttk.Button(top,text="Learned",command=self.learned).grid(row=0,column=3)
        ttk.Button(top,text="Difficult",command=self.difficult).grid(row=0,column=4)
        ttk.Button(top,text="Import CSV",command=self.import_csv).grid(row=0,column=5)
        ttk.Button(top,text="Stats",command=self.stats).grid(row=0,column=6)
        ttk.Button(top,text="Dark",command=self.toggle).grid(row=0,column=7)

        self.band=tk.StringVar(value="All")
        ttk.Combobox(root,textvariable=self.band,values=["All","6","7","8","9"]).pack()

        self.current=None
        self.seed_data()
        self.next_word()

    def seed_data(self):
        if cur.execute("SELECT COUNT(*) FROM words").fetchone()[0]==0:
            data=[
            ("abundant","existing in large quantities","The country has abundant resources.",7),
            ("meticulous","very careful","She was meticulous in her research.",8),
            ("innovative","introducing new ideas","An innovative solution was proposed.",7)]
            cur.executemany("INSERT OR IGNORE INTO words(word,meaning,example,band) VALUES(?,?,?,?)",data)
            conn.commit()

    def get_words(self):
        if self.band.get()=="All":
            return cur.execute("SELECT * FROM words").fetchall()
        return cur.execute("SELECT * FROM words WHERE band=?",(int(self.band.get()),)).fetchall()

    def next_word(self):
        words=self.get_words()
        if not words: return
        self.current=random.choice(words)
        self.word.config(text=self.current[1])
        self.meaning.config(text="")
        self.example.config(text="")

    def show(self):
        self.meaning.config(text=self.current[2])
        self.example.config(text=self.current[3])

    def speak(self):
        engine.say(self.current[1])
        engine.runAndWait()

    def learned(self):
        cur.execute("UPDATE words SET learned=1,difficult=0 WHERE id=?",(self.current[0],))
        conn.commit()

    def difficult(self):
        cur.execute("UPDATE words SET difficult=1 WHERE id=?",(self.current[0],))
        conn.commit()

    def import_csv(self):
        f=filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
        if not f: return
        df=pd.read_csv(f)
        for _,r in df.iterrows():
            cur.execute("INSERT OR IGNORE INTO words(word,meaning,example,band) VALUES(?,?,?,?)",
                        (r["word"],r["meaning"],r.get("example",""),int(r["band"])))
        conn.commit()
        messagebox.showinfo("Done","Words imported")

    def stats(self):
        total=cur.execute("SELECT COUNT(*) FROM words").fetchone()[0]
        learned=cur.execute("SELECT COUNT(*) FROM words WHERE learned=1").fetchone()[0]
        diff=cur.execute("SELECT COUNT(*) FROM words WHERE difficult=1").fetchone()[0]
        streak=cur.execute("SELECT streak FROM stats WHERE id=1").fetchone()[0]
        messagebox.showinfo("Stats",f"Total:{total}\nLearned:{learned}\nDifficult:{diff}\nStreak:{streak}")

    def toggle(self):
        self.dark=not self.dark
        bg="#222" if self.dark else "white"
        fg="white" if self.dark else "black"
        self.root.configure(bg=bg)
        self.word.configure(bg=bg,fg=fg)
        self.meaning.configure(bg=bg,fg=fg)
        self.example.configure(bg=bg,fg=fg)

root=tk.Tk()
App(root)
root.mainloop()
