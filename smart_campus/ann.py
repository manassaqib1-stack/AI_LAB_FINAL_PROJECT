"""ANN priority prediction: binary Perceptron baseline and multiclass MLP."""
import math
import random

FEATURES = ["role", "request_type", "severity", "time_sensitivity", "crowd_level", "distance", "eligibility"]
CLASSES = ["Critical", "High", "Normal", "Low"]


def sigmoid(value):
    """Return a numerically stable logistic activation."""
    value = max(-30.0, min(30.0, value))
    return 1.0 / (1.0 + math.exp(-value))


def softmax(values):
    """Convert output logits into a probability distribution."""
    peak = max(values)
    exps = [math.exp(max(-30.0, min(30.0, v - peak))) for v in values]
    total = sum(exps) or 1.0
    return [v / total for v in exps]


def encode_request(request):
    """Encode structured request fields as seven normalized ANN features."""
    role = {"student": 0.25, "instructor": 0.65, "staff": 1.0}.get(request["role"], 0.25)
    req = {"navigation_only": 0.0, "eligibility_check": 0.15, "booking_or_scheduling": 0.45,
           "urgent_service_request": 0.8, "full_service_request": 1.0}.get(request["request_type"], 0.0)
    severity = max(0, min(10, int(request.get("severity", 1)))) / 10
    urgency = max(0, min(10, int(request.get("time_sensitivity", 1)))) / 10
    crowd = max(0, min(10, int(request.get("crowd_level", 1)))) / 10
    distance = max(0, min(20, float(request.get("distance", 1)))) / 20
    eligible = 1.0 if request.get("eligible", True) else 0.0
    return [role, req, severity, urgency, crowd, distance, eligible]


def train_perceptron(epochs=80, learning_rate=0.15):
    """Train a deterministic binary urgency Perceptron on illustrative labelled examples."""
    samples = [([0.2, 0.8, 1.0, 1.0, 0.6, 0.2, 1.0], 1),
               ([0.6, 1.0, 0.9, 0.9, 0.8, 0.5, 1.0], 1),
               ([1.0, 0.8, 0.8, 1.0, 0.3, 0.1, 1.0], 1),
               ([0.2, 0.0, 0.1, 0.1, 0.1, 0.2, 1.0], 0),
               ([0.6, 0.2, 0.2, 0.2, 0.2, 0.1, 1.0], 0),
               ([0.2, 0.4, 0.3, 0.2, 0.3, 0.4, 1.0], 0)]
    weights, bias = [0.0] * 7, 0.0
    for _ in range(epochs):
        for features, target in samples:
            prediction = 1 if sum(w*x for w, x in zip(weights, features)) + bias >= 0.5 else 0
            error = target - prediction
            weights = [w + learning_rate * error * x for w, x in zip(weights, features)]
            bias += learning_rate * error
    return weights, bias


def predict_perceptron(features, model=None):
    """Return binary urgent/non-urgent prediction from the Perceptron baseline."""
    weights, bias = model or train_perceptron()
    score = sum(w*x for w, x in zip(weights, features)) + bias
    return {"prediction": "Urgent" if score >= 0.5 else "Not Urgent", "score": round(score, 4)}


def _training_data():
    """Build a small deterministic synthetic training set for the four priority classes."""
    rows = []
    random.seed(17)
    for _ in range(240):
        x = [random.random() for _ in range(7)]
        urgency_score = 0.34*x[2] + 0.30*x[3] + 0.17*x[1] + 0.10*x[4] + 0.09*x[0]
        if x[2] > .88 and x[3] > .85:
            label = 0
        elif urgency_score > .57:
            label = 1
        elif urgency_score > .31:
            label = 2
        else:
            label = 3
        rows.append((x, label))
    return rows


def train_mlp(epochs=180, learning_rate=0.18):
    """Train a two-hidden-layer 7-4-4-4 MLP using backpropagation and softmax output."""
    rng = random.Random(23)
    sizes = (7, 4, 4, 4)
    weights = [[[rng.uniform(-0.35, 0.35) for _ in range(sizes[layer])] for _ in range(sizes[layer+1])] for layer in range(3)]
    biases = [[0.0 for _ in range(sizes[layer+1])] for layer in range(3)]
    data = _training_data()
    for _ in range(epochs):
        for x, label in data:
            a0 = x
            z1 = [sum(w*v for w, v in zip(row, a0)) + b for row, b in zip(weights[0], biases[0])]
            a1 = [sigmoid(v) for v in z1]
            z2 = [sum(w*v for w, v in zip(row, a1)) + b for row, b in zip(weights[1], biases[1])]
            a2 = [sigmoid(v) for v in z2]
            z3 = [sum(w*v for w, v in zip(row, a2)) + b for row, b in zip(weights[2], biases[2])]
            out = softmax(z3)
            d3 = [out[i] - (1.0 if i == label else 0.0) for i in range(4)]
            d2 = [sum(weights[2][k][j]*d3[k] for k in range(4))*a2[j]*(1-a2[j]) for j in range(4)]
            d1 = [sum(weights[1][k][j]*d2[k] for k in range(4))*a1[j]*(1-a1[j]) for j in range(4)]
            for k in range(4):
                for j in range(4): weights[2][k][j] -= learning_rate*d3[k]*a2[j]
                biases[2][k] -= learning_rate*d3[k]
            for k in range(4):
                for j in range(4): weights[1][k][j] -= learning_rate*d2[k]*a1[j]
                biases[1][k] -= learning_rate*d2[k]
            for k in range(4):
                for j in range(7): weights[0][k][j] -= learning_rate*d1[k]*a0[j]
                biases[0][k] -= learning_rate*d1[k]
    return weights, biases


def predict_mlp(features, model=None):
    """Predict Critical, High, Normal or Low priority and return class probabilities."""
    weights, biases = model or train_mlp()
    activation = features
    for layer in range(2):
        activation = [sigmoid(sum(w*v for w, v in zip(row, activation)) + b) for row, b in zip(weights[layer], biases[layer])]
    logits = [sum(w*v for w, v in zip(row, activation)) + b for row, b in zip(weights[2], biases[2])]
    probabilities = softmax(logits)
    index = max(range(4), key=lambda i: probabilities[i])
    return {"priority": CLASSES[index], "probabilities": {CLASSES[i]: round(probabilities[i], 4) for i in range(4)}}
