"""
Crée le tout premier compte administrateur.
Aucune route API ne permet de créer un admin — c'est volontaire,
pour éviter qu'un rôle admin ne soit créé depuis l'extérieur.

Usage (depuis la racine du projet) :
    python database/seed_admin.py
"""
import sys
from pathlib import Path
from getpass import getpass

sys.path.append(str(Path(__file__).resolve().parent.parent))

from shared.database import SessionLocal
from shared.models import User, RoleEnum
from shared.security import hash_password


def main():
    email = input("Email de l'administrateur : ").strip()
    password = getpass("Mot de passe : ")
    nom = input("Nom : ").strip()
    prenom = input("Prénom : ").strip()

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            print("Un utilisateur avec cet email existe déjà.")
            return

        admin = User(
            email=email,
            password_hash=hash_password(password),
            role=RoleEnum.admin,
            nom=nom,
            prenom=prenom,
            is_verified=True,
        )
        db.add(admin)
        db.commit()
        print(f"Compte administrateur créé pour {email}.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
