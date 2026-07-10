# app/ml_model.py

class TrendingModel:
    def __init__(self, threshold: float = 0.5):
        """
        threshold : seuil pour considérer un produit comme tendance
        """
        self.threshold = threshold
        self.trained = False

    def train(self, products):
        """
        Entraîne le modèle : ici simple, on considère juste que le modèle est prêt
        """
        self.trained = True

        # Debug : affichage distribution des classes
        trending_counts = {"0": 0, "1": 0}
        for p in products:
            if p.trending == 1:
                trending_counts["1"] += 1
            else:
                trending_counts["0"] += 1
        print("Distribution des classes :")
        print(trending_counts)
        print("Modèle entraîné")

    def predict(self, product):
        """
        Prédit si le produit est tendance selon une moyenne pondérée des métriques.
        Retourne 1 si tendance, 0 sinon.
        """
        if not self.trained:
            return 0

        # Normalisation simple selon valeurs maximales observées
        score = (
            product.nombre_clics / 150+
            product.nombre_achats / 50 +
            product.note_moyenne / 4 +
            product.nombre_partages / 50
        ) / 4

        return 1 if score >= self.threshold else 0