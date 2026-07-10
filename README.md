cat > README.md << 'EOF'
# Projet IA FastAPI - ZANDOO

## 1. Installer les dépendances
```bash
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements.txt

Linux - XAMPP
Bash
/opt/lampp/bin/mysql -u root -e "CREATE DATABASE projet_ai_ead;"
/opt/lampp/bin/mysql -u root projet_ai_ead < database/projet_ai_ead.sql
Windows - XAMPP
cmd
C:\xampp\mysql\bin\mysql.exe -u root -e "CREATE DATABASE projet_ai_ead;"
C:\xampp\mysql\bin\mysql.exe -u root projet_ai_ead < database\projet_ai_ead.sql
Windows - MySQL natif
cmd
mysql -u root -p -e "CREATE DATABASE projet_ai_ead;"
mysql -u root -p projet_ai_ead < database\projet_ai_ead.sql
3. Configurer .env
Bash
cp .env.example .env
Modifie .env si ton mot de passe MySQL n'est pas vide.

4. Lancer l'app
Bash
uvicorn app.main:app --reload
Ouvre : http://127.0.0.1:8000
