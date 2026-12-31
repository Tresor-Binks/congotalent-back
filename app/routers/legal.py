"""Pages publiques exigées par les magasins d'applications."""

from html import escape

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.core.config import get_settings

router = APIRouter(prefix="/legal", include_in_schema=False)


def _page(title: str, sections: list[tuple[str, str]]) -> HTMLResponse:
    contact = get_settings().support_email
    if contact:
        sections = sections + [("Contact", f"Écrivez à {contact}.")]
    body = "".join(f"<h2>{escape(h)}</h2><p>{escape(t)}</p>" for h, t in sections)
    return HTMLResponse(
        "<!doctype html><html lang='fr'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{escape(title)} · CongoTalent</title>"
        "<body style='font:16px/1.6 sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem'>"
        f"<h1>{escape(title)}</h1>{body}</body></html>"
    )


@router.get("/privacy")
def privacy():
    return _page("Politique de confidentialité", [
        ("Données enregistrées", "Compte (nom, e-mail, téléphone, ville, sexe pour les particuliers), "
         "profil, photo, CV et justificatifs, annonces, candidatures, commentaires et notifications."),
        ("Usage", "Ces données servent au fonctionnement de la mise en relation professionnelle."),
        ("Visibilité", "Votre téléphone et votre e-mail ne sont visibles que si vous l'autorisez ou aux "
         "recruteurs à qui vous postulez. Votre CV n'est transmis qu'à eux ou publié avec votre demande."),
        ("Notifications", "Si vous les acceptez, un identifiant de votre appareil est enregistré et les "
         "messages passent, chiffrés, par le service de notification de votre navigateur."),
        ("Vos droits", "Vous pouvez modifier votre profil et supprimer votre compte à tout moment."),
    ])


@router.get("/terms")
def terms():
    return _page("Conditions d'utilisation", [
        ("Objet", "CongoTalent met en relation des candidats, des particuliers et des entreprises."),
        ("Publications", "Elles doivent être exactes, licites et respectueuses. Les annonces frauduleuses "
         "peuvent être masquées et les comptes suspendus."),
        ("Vérification", "Le badge « Entreprise vérifiée » atteste l'examen des justificatifs fournis, "
         "sans garantir chaque offre."),
        ("Frais", "Ne versez jamais d'argent pour obtenir un emploi et signalez toute demande de ce type."),
    ])


@router.get("/delete-account")
def delete_account():
    return _page("Supprimer mon compte", [
        ("Depuis l'application", "Profil, puis Paramètres, puis « Supprimer mon compte ». "
         "Votre mot de passe est demandé."),
        ("Ce qui est effacé", "Le compte, le profil, les fichiers, les annonces et les candidatures."),
        ("Sans accès à l'application", "Contactez-nous depuis l'adresse e-mail de votre compte."),
    ])
