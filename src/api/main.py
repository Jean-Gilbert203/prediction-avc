import pandas as pd
import joblib
import logging
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import os
from datetime import datetime
from fastapi.responses import HTMLResponse



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api_avc")

app = FastAPI(title="API Prediction AVC")

app.mount("/static", StaticFiles(directory="front-end"), name="static")

artefact = joblib.load("modele/modele_avc.pkl")
modele = artefact["modele"]
scaler = artefact["scaler"]
colonnes_numeriques = artefact["colonnes_numeriques"]
colonnes_features = artefact["colonnes_features"]


@app.get("/")
def accueil():
    return FileResponse("front-end/index.html")



@app.get("/health")
def health():
    return {"status": "ok"}

class Patient(BaseModel):
    gender: str = Field(..., pattern="^(Male|Female)$")
    age: float = Field(..., ge=0, le=120)
    hypertension: int = Field(..., ge=0, le=1)
    heart_disease: int = Field(..., ge=0, le=1)
    ever_married: str = Field(..., pattern="^(Yes|No)$")
    work_type: str = Field(..., pattern="^(Private|Self-employed|Govt_job|children|Never_worked)$")
    Residence_type: str = Field(..., pattern="^(Urban|Rural)$")
    avg_glucose_level: float = Field(..., ge=20, le=600)
    bmi: float = Field(..., ge=10, le=70)
    smoking_status: str = Field(..., pattern="^(never smoked|formerly smoked|smokes|Unknown)$")



@app.post("/predict")
def predict(patient: Patient):
    try:
        logger.info(f"Requete recue : age={patient.age}, hypertension={patient.hypertension}")
        df = pd.DataFrame([patient.model_dump()])

        colonnes_categorielles = ['gender', 'ever_married', 'work_type',
                                'Residence_type', 'smoking_status']
        df = pd.get_dummies(df, columns=colonnes_categorielles, drop_first=True)

        df = df.reindex(columns=colonnes_features, fill_value=0)

        df[colonnes_numeriques] = scaler.transform(df[colonnes_numeriques])

        prediction = modele.predict(df)[0]
        probabilite = modele.predict_proba(df)[0][1]

        pourcentage = round(float(probabilite) * 100, 2)
        if pourcentage >= 50:
            niveau_risque = "eleve"
        elif pourcentage >= 20:
            niveau_risque = "modere"
        else:
            niveau_risque = "faible"
        logger.info(f"Prediction : stroke_risque={int(prediction)}, probabilite={round(float(probabilite),4)}")

        log_entry = patient.model_dump()
        log_entry["timestamp"] = datetime.now().isoformat()
        log_entry["stroke_risque"] = int(prediction)
        os.makedirs("monitoring", exist_ok=True)
        pd.DataFrame([log_entry]).to_csv(
            "monitoring/logs_production.csv",
            mode="a",
            header=not os.path.exists("monitoring/logs_production.csv"),
            index=False
        )

        return {
            "stroke_risque": int(prediction),
            "probabilite": round(float(probabilite), 4),
            "niveau_risque": niveau_risque
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur de prediction : {str(e)}")


@app.get("/monitoring", response_class=HTMLResponse)
def monitoring():
    chemin_log = "monitoring/logs_production.csv"
    if not os.path.exists(chemin_log):
        return "<h1>Pas encore de logs</h1><p>Faites quelques prédictions d'abord.</p>"

    try:
        actuel = pd.read_csv(chemin_log)
        if len(actuel) < 10:
            return (f"<h1>Pas assez de logs</h1><p>{len(actuel)} requête(s) enregistrée(s), "
                    "il en faut au moins 10 (idéalement 15).</p>")

        from evidently import Report
        from evidently.presets import DataDriftPreset

        ref = pd.read_csv("data/healthcare-dataset-stroke-data.csv")
        ref = ref.drop(columns=["id", "stroke"]).dropna()
        ref = ref[ref["gender"] != "Other"]

        cols = [c for c in ref.columns if c in actuel.columns]

        report = Report([DataDriftPreset()])
        snapshot = report.run(actuel[cols], ref[cols])
        snapshot.save_html("monitoring/rapport_drift.html")
        with open("monitoring/rapport_drift.html", "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.exception("Erreur monitoring")
        return f"<h1>Erreur de monitoring</h1><pre>{type(e).__name__}: {e}</pre>"

