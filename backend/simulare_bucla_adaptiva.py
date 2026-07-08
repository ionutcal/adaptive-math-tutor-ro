"""
Simularea buclei adaptive de control pentru trei profile sintetice de utilizator.

Scriptul implementeaza numeric ecuatiile din subsecțiunea 4.1.3
a lucrarii si produce o figura cu evolutia scorului Progres pe 60 de pasi, pentru trei
profile de elev cu rate fixe de raspunsuri corecte.

"""

import numpy as np
import matplotlib.pyplot as plt


# Parametrii algoritmului
INCREMENT_CORECT = 3        # delta pentru raspuns corect
INCREMENT_GRESIT = -2       # delta pentru raspuns gresit
SCOR_MIN = 0                # limita inferioara a saturarii
SCOR_MAX = 100              # limita superioara a saturarii
PRAG_NIVEL_1 = 40           # tranzitie catre nivelul 2 al dificultatii
PRAG_NIVEL_2 = 80           # tranzitie catre nivelul 3 al dificultatii

# Parametrii simularii
NUMAR_PASI = 60             # numarul de exercitii simulate per profil
SAMANTA = 42                # seed pentru reproductibilitate


def actualizeaza_scor(scor_curent, este_corect):
    """Ecuatia de stare (4.2) cu saturare."""
    delta = INCREMENT_CORECT if este_corect else INCREMENT_GRESIT
    return max(SCOR_MIN, min(SCOR_MAX, scor_curent + delta))


def simuleaza_traiectorie(rata_corect, n_pasi, scor_initial=0, rng=None):
    """Simuleaza evolutia scorului pentru un elev cu rata fixa de raspunsuri corecte."""
    if rng is None:
        rng = np.random.default_rng()
    scoruri = [scor_initial]
    scor = scor_initial
    for _ in range(n_pasi):
        este_corect = rng.random() < rata_corect
        scor = actualizeaza_scor(scor, este_corect)
        scoruri.append(scor)
    return np.array(scoruri)


def ruleaza_simulare():
    profile = {
        "Elev avansat (90% corect)": 0.90,
        "Elev mediu (60% corect)": 0.60,
        "Elev cu lacune (30% corect)": 0.30,
    }
    culori = {
        "Elev avansat (90% corect)": "#10b981",
        "Elev mediu (60% corect)": "#6366f1",
        "Elev cu lacune (30% corect)": "#e11d48",
    }

    fig, ax = plt.subplots(figsize=(10, 5.5))

    # Benzi de fundal pentru cele trei niveluri cuantizate ale dificultății
    ax.axhspan(0, PRAG_NIVEL_1, alpha=0.10, color="#fbbf24")
    ax.axhspan(PRAG_NIVEL_1, PRAG_NIVEL_2, alpha=0.10, color="#3b82f6")
    ax.axhspan(PRAG_NIVEL_2, SCOR_MAX, alpha=0.10, color="#10b981")

    # Etichete pentru zonele de dificultate (în partea dreaptă a graficului)
    ax.text(NUMAR_PASI + 0.5, 20, "Nivel 1\n(ușor)", fontsize=9, va="center", color="#92400e")
    ax.text(NUMAR_PASI + 0.5, 60, "Nivel 2\n(mediu)", fontsize=9, va="center", color="#1e40af")
    ax.text(NUMAR_PASI + 0.5, 90, "Nivel 3\n(avansat)", fontsize=9, va="center", color="#065f46")

    # Liniile orizontale ale pragurilor
    ax.axhline(PRAG_NIVEL_1, color="#9ca3af", linestyle="--", linewidth=0.8)
    ax.axhline(PRAG_NIVEL_2, color="#9ca3af", linestyle="--", linewidth=0.8)

    # Traiectoriile simulate
    for i, (nume, rata) in enumerate(profile.items()):
        rng = np.random.default_rng(SAMANTA + i * 7)
        scoruri = simuleaza_traiectorie(rata, NUMAR_PASI, rng=rng)
        ax.plot(scoruri, color=culori[nume], linewidth=2.2, label=nume)

    ax.set_xlabel("Pasul k (numarul exercitiului)", fontsize=11)
    ax.set_ylabel("Scor de progres  $s_k$", fontsize=11)
    ax.set_xlim(0, NUMAR_PASI)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.legend(loc="lower right", fontsize=10, framealpha=0.95)
    ax.grid(True, alpha=0.25, linewidth=0.5)
    ax.set_title(
        "Evolutia scorului de progres pentru trei profile sintetice",
        fontsize=12, pad=12,
    )

    plt.tight_layout()
    plt.savefig("simulare_bucla_adaptiva.png", dpi=200, bbox_inches="tight")
    print("Imaginea salvata: simulare_bucla_adaptiva.png")

    # Tiparim valorile finale pentru a putea referi in text
    print("\nValorile finale ale scorului dupa", NUMAR_PASI, "exercitii:")
    for i, (nume, rata) in enumerate(profile.items()):
        rng = np.random.default_rng(SAMANTA + i * 7)
        scoruri = simuleaza_traiectorie(rata, NUMAR_PASI, rng=rng)
        print(f"  {nume}: scor final = {scoruri[-1]}, scor mediu în ultimii 20 pasi = {scoruri[-20:].mean():.1f}")


if __name__ == "__main__":
    ruleaza_simulare()
