const champAge = document.querySelector('input[name="age"]');
const champWorkType = document.getElementById("work-type");

champAge.addEventListener("input", function () {
    const age = parseFloat(champAge.value);

    for (const option of champWorkType.options) {
        option.disabled = false;
    }

    if (isNaN(age)) {
        return;
    }

    if (age < 16) {
        champWorkType.value = "children";
        for (const option of champWorkType.options) {
            if (option.value !== "children") {
                option.disabled = true;
            }
        }
    } else {
        for (const option of champWorkType.options) {
            if (option.value === "children") {
                option.disabled = true;
            }
        }
        if (champWorkType.value === "children") {
            champWorkType.value = "Private";
        }
    }
});

function valeursHorsPlage(donnees) {
    const alertes = [];
    if (donnees.age > 82) {
        alertes.push("l'âge");
    }
    if (donnees.avg_glucose_level < 55 || donnees.avg_glucose_level > 272) {
        alertes.push("la glycémie");
    }
    return alertes;
}

document.getElementById("formulaire").addEventListener("submit", async function (e) {
    e.preventDefault();

    const bouton = e.target.querySelector("button");
    const resultatDiv = document.getElementById("resultat");
    const plageDiv = document.getElementById("plage");

    const donnees = Object.fromEntries(new FormData(e.target));
    donnees.age = parseFloat(donnees.age);
    donnees.hypertension = parseInt(donnees.hypertension);
    donnees.heart_disease = parseInt(donnees.heart_disease);
    donnees.avg_glucose_level = parseFloat(donnees.avg_glucose_level);
    donnees.bmi = parseFloat(donnees.bmi);

    // const horsPlage = valeursHorsPlage(donnees);
    // if (horsPlage.length > 0) {
    //     plageDiv.textContent = "Attention : " + horsPlage.join(" et ") +
    //         " sort de la plage observée à l'entraînement (âge jusqu'à 82 ans, glycémie de 55 à 272 mg/dL). Le niveau affiché est peu fiable.";
    // } else {
    //     plageDiv.textContent = "";
    // }

    bouton.disabled = true;
    bouton.textContent = "Calcul en cours...";

    try {
        const reponse = await fetch("/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(donnees)
        });

        if (!reponse.ok) {
            resultatDiv.className = "risque";
            resultatDiv.textContent = "Erreur : données invalides.";
            return;
        }

        const resultat = await reponse.json();

        const messages = {
            eleve: "Niveau de risque élevé - consultez un professionnel de santé",
            modere: "Niveau de risque modéré - une surveillance est recommandée",
            faible: "Niveau de risque faible"
        };
        const classes = {
            eleve: "risque",
            modere: "risque-modere",
            faible: "sans-risque"
        };

        resultatDiv.className = classes[resultat.niveau_risque];
        resultatDiv.textContent = messages[resultat.niveau_risque];
    } catch (erreur) {
        resultatDiv.className = "risque";
        resultatDiv.textContent = "Le serveur ne répond pas. Réessayez dans une minute.";
    } finally {
        bouton.disabled = false;
        bouton.textContent = "Estimer le risque";
    }
});