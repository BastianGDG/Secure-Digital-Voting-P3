from flask import Blueprint, render_template
from config import limiter
from tools import parties, abbreviations
from pathlib import Path
import json

results_reciept_bp = Blueprint("results_reciept", __name__)

results_cache = None

@results_reciept_bp.get("/reciept")
@limiter.limit("20 per minute")
def confirmation():
    return render_template(
        "confirmation.html"
    )

@results_reciept_bp.get("/results")
def results():
    global results_cache

    if results_cache is None:

        if Path("results.json").exists():
            with open("results.json","r",encoding="utf-8") as f:
                results_cache = json.load(f)

        else:
            return render_template(
                "results_pending.html"
            )

    else:
        return render_template(
                    "results.html",
                    result_party = results_cache["parties"],
                    parties = parties,
                    abbreviations = abbreviations,
                    result_member = results_cache["result_member"],
                    party_sum = results_cache["party_sum"]
                )