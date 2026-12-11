"""Rich multi-discipline university seed catalog for EduAI (ML, Distributed Systems, Algorithms, DBMS)."""

from typing import Any, Dict, List


def build_seed_courses_catalog() -> List[Dict[str, Any]]:
    return [
        {
            "slug": "ml-101",
            "teacher_email": "teacher.alan@eduai.edu",
            "title": "Introduction to Machine Learning",
            "description": "Foundational statistical learning theory covering supervised regression, probabilistic classification, loss optimization, regularization, and bias-variance generalization diagnostics.",
            "subject_domain": "Computer Science & Artificial Intelligence",
            "academic_level": "Undergraduate",
            "semester_or_year": "Semester 5",
            "teaching_style": "Rigorous Mathematical Derivations + Applied Python Implementation",
            "duration_hours": 12.0,
            "sections": [
                {
                    "section_number": 1,
                    "module_title": "Module 1: Statistical Regression & Optimization",
                    "title": "Supervised Learning & Statistical Formulations",
                    "duration_minutes": 25,
                    "bloom_level": "Understand",
                    "exam_importance": 9,
                    "introduction": (
                        "Supervised machine learning formalizes how statistical models discover input-output mappings from labeled empirical observations. "
                        "Rather than hardcoding brittle heuristic rules, a learning algorithm searches a parameterized hypothesis space to minimize an empirical risk functional over training samples while preserving out-of-sample generalization. "
                        "In this opening chapter, we establish formal supervised learning notation, derive Ordinary Least Squares and Gradient Descent updates for continuous regression, and inspect numerical convergence behavior."
                    ),
                    "learning_objectives": [
                        "Formalize hypothesis classes, feature matrices, and empirical risk minimization objectives.",
                        "Derive the closed-form Normal Equation and iterative Gradient Descent rule for Mean Squared Error.",
                        "Diagnose learning-rate instability, feature scaling sensitivity, and convergence criteria in regression.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "Empirical Risk & Linear Hypothesis Spaces",
                            "lesson_overview": "Define datasets, hypothesis representations, and squared error loss functions rigorously.",
                            "topics": [
                                {
                                    "tag": "empirical_risk",
                                    "topic_title": "Empirical Risk Minimization & Hypothesis Formulation",
                                    "definition": "Empirical Risk Minimization (ERM) selects hypothesis parameters theta that minimize average training loss across N observed input-target pairs (x^(i), y^(i)).",
                                    "detailed_explanation": (
                                        "Given a dataset D = {(x^(i), y^(i))}_{i=1..N} drawn from an unknown joint distribution P(X, Y), true population risk E[L(h(X), Y)] cannot be computed directly because P(X, Y) is unobserved. "
                                        "ERM approximates expected risk using the sample mean over D. For linear regression with feature vector x in R^d (augmented with bias x_0 = 1), the hypothesis is h_theta(x) = theta^T x. "
                                        "Choosing squared error loss L(y_hat, y) = (y_hat - y)^2 penalizes large prediction deviations quadratically and yields a smooth, convex objective function J(theta) = (1 / 2N) * sum((theta^T x^(i) - y^(i))^2). Convexity guarantees that any stationary point where grad J(theta) = 0 is a global minimum."
                                    ),
                                    "step_by_step": [
                                        "Represent each sample as feature vector x in R^(d+1) with leading 1 for intercept theta_0.",
                                        "Compute predictions y_hat = X theta in vectorized matrix form.",
                                        "Evaluate Mean Squared Error objective J(theta) = (1/2N) ||X theta - y||_2^2.",
                                        "Confirm Hessian H = (1/N) X^T X is positive semi-definite (convex optimization landscape).",
                                    ],
                                    "technical_detail": "J(theta) = (1 / (2N)) * sum_{i=1..N} (theta^T x^(i) - y^(i))^2\nNormal Equation: theta* = (X^T X)^{-1} X^T y",
                                    "worked_example": (
                                        "Suppose we predict house price y (in $100k) from size x in {(1, 2), (2, 4), (3, 6)}. With theta_0 = 0 and theta_1 = 1.5, predictions are [1.5, 3.0, 4.5] and residuals are [-0.5, -1.0, -1.5], giving J(theta) = (0.25 + 1.0 + 2.25) / 6 = 0.583. Adjusting theta_1 to 2.0 reduces residuals and J(theta) identically to 0."
                                    ),
                                    "practical_application": "Baseline demand forecasting, sensor calibration curves, and econometrics pricing models rely on interpretable linear ERM estimators.",
                                }
                            ],
                        },
                        {
                            "lesson_number": 2,
                            "lesson_title": "Gradient Descent & Iterative Optimization",
                            "lesson_overview": "Contrast closed-form normal equations with scalable first-order iterative gradient updates.",
                            "topics": [
                                {
                                    "tag": "gradient_descent",
                                    "topic_title": "Batch, Stochastic, and Mini-Batch Gradient Descent",
                                    "definition": "Gradient Descent iteratively updates parameter vector theta in the opposite direction of the loss gradient weighted by step size alpha: theta := theta - alpha * grad J(theta).",
                                    "detailed_explanation": (
                                        "While the Normal Equation computes theta* directly in O(d^3 + N d^2) time via matrix inversion, inverting X^T X becomes computationally prohibitive when feature dimension d exceeds tens of thousands or when X^T X is singular due to collinear features. "
                                        "First-order Gradient Descent avoids matrix inversion by stepping iteratively downhill. Batch GD averages gradients over all N points per update (exact direction, high per-step cost). Stochastic GD updates from a single sample (noisy updates that help escape shallow plateaus in non-convex models). Mini-batch GD computes gradients across b samples (typically b = 32..256), maximizing GPU/SIMD cache efficiency while stabilizing variance. Proper feature standardization z = (x - mu)/sigma ensures isotropic level contours so learning rate alpha converges rapidly without zig-zagging."
                                    ),
                                    "step_by_step": [
                                        "Standardize numeric features to zero mean and unit variance using training-set statistics only.",
                                        "Initialize theta = 0 (or small random weights) and select step size alpha (e.g., 0.01).",
                                        "Evaluate gradient g = (1/N) X^T (X theta - y) and update theta <- theta - alpha * g.",
                                        "Monitor ||g||_2 and validation loss delta until convergence tolerance < 1e-6.",
                                    ],
                                    "technical_detail": "def gd_step(X, y, theta, alpha=0.05):\n    grad = (X.T @ (X @ theta - y)) / len(y)\n    return theta - alpha * grad",
                                    "worked_example": "For J(theta) = theta^2 starting at theta = 4 with alpha = 0.25, grad = 2*theta = 8. Update 1: theta = 4 - 0.25(8) = 2.0. Update 2: theta = 2 - 0.25(4) = 1.0, geometrically halving toward optimum 0.",
                                    "practical_application": "Large-scale neural networks and streaming click-through-rate systems train billions of weights exclusively via mini-batch gradient variants.",
                                }
                            ],
                        },
                    ],
                    "practical_applications": [
                        "Financial time-series regression for risk sensitivity beta estimation.",
                        "Real-time telemetry anomaly baselines in industrial IoT deployments.",
                        "Feature-weighted clinical dosage modeling with interpretable linear coefficients.",
                    ],
                    "important_points": [
                        "MSE loss penalizes large outliers quadratically; verify residual plots before deploying unweighted OLS.",
                        "Always compute standardization mean/std strictly on training data before transforming validation or test splits to prevent leakage.",
                        "Too large a learning rate alpha causes divergence (oscillating explosion); too small slows training excessively.",
                    ],
                    "summary": (
                        "Supervised regression learns parameterized functions from labeled pairs using Empirical Risk Minimization. "
                        "Closed-form normal equations provide exact analytical solutions for modest dimensions, whereas standardized mini-batch Gradient Descent scales cleanly to massive feature sets and general differentiable losses."
                    ),
                    "short_summary": "Empirical Risk Minimization fits regression hypotheses by minimizing Mean Squared Error via analytical normal equations or iterative Gradient Descent.",
                    "practice_questions": [
                        {
                            "question": "Why does feature scaling accelerate Gradient Descent convergence without changing the optimal solution of OLS?",
                            "hint": "Compare Hessian condition number and elliptical loss contours before and after standardization.",
                            "answer_outline": "Unscaled features stretch loss contours into narrow ellipses, forcing small learning rates to avoid oscillation along steep axes. Standardization yields nearly spherical contours allowing uniform progress.",
                        },
                        {
                            "question": "When should an engineer prefer Mini-Batch Gradient Descent over the analytical Normal Equation?",
                            "hint": "Examine asymptotic time complexity in dimension d and online streaming updates.",
                            "answer_outline": "When d > 10,000 (where O(d^3) inversion bottlenecks), when X^T X is ill-conditioned, or when training data streams continuously.",
                        },
                    ],
                    "references": [
                        "Hastie, Tibshirani & Friedman — The Elements of Statistical Learning (Ch. 3)",
                        "Bishop, C. — Pattern Recognition and Machine Learning (Ch. 1 & 3)",
                    ],
                    "exam_important_topics": ["Mean Squared Error", "Normal Equation", "Gradient Descent", "Feature Scaling"],
                    "narration_script": (
                        "Welcome to Supervised Learning and Statistical Formulations. In supervised learning, algorithms learn mappings from labeled training inputs x to target outputs y by minimizing empirical risk. "
                        "For continuous regression, Mean Squared Error averages squared prediction residuals across training samples, producing a smooth convex objective. "
                        "While the analytical Normal Equation solves optimal weights in one closed-form matrix computation, high-dimensional datasets rely on iterative Gradient Descent updates along the negative loss gradient. Standardizing features ensures rapid, stable convergence toward the global minimum."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "Which loss objective is standard for continuous linear regression under Empirical Risk Minimization?",
                            "options": ["Mean Squared Error (MSE)", "Categorical Cross-Entropy", "Hinge Margin Loss", "Jaccard Overlap"],
                            "correct_answer": "Mean Squared Error (MSE)",
                            "explanation": "MSE measures average squared prediction residuals (y_hat - y)^2, forming a convex differentiable objective for continuous regression.",
                            "concept_tag": "empirical_risk",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "mcq",
                            "question_text": "Why do practitioners prefer Gradient Descent over the Normal Equation when feature dimension d = 100,000?",
                            "options": [
                                "Matrix inversion in the Normal Equation scales as O(d^3), making it computationally prohibitive",
                                "The Normal Equation only works on categorical labels",
                                "Gradient Descent requires no training labels",
                                "Gradient Descent guarantees zero training error on noisy data",
                            ],
                            "correct_answer": "Matrix inversion in the Normal Equation scales as O(d^3), making it computationally prohibitive",
                            "explanation": "Inverting (X^T X) of size d x d costs roughly O(d^3) time and O(d^2) memory, whereas first-order gradient steps cost O(N*d).",
                            "concept_tag": "gradient_descent",
                            "bloom_level": "Analyze",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: Feature scaling parameters (mean and standard deviation) must be computed on the entire dataset including the test split before training.",
                            "options": ["True", "False"],
                            "correct_answer": "False",
                            "explanation": "Computing scaling statistics across the test split causes data leakage and yields overly optimistic evaluation metrics.",
                            "concept_tag": "gradient_descent",
                            "bloom_level": "Evaluate",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "In the gradient descent update theta := theta - alpha * grad J(theta), the hyperparameter alpha is called the ________.",
                            "correct_answer": "learning rate",
                            "explanation": "The learning rate alpha scales the step size along the negative gradient.",
                            "concept_tag": "gradient_descent",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "short_answer",
                            "question_text": "Compare Batch Gradient Descent and Mini-Batch Gradient Descent in terms of gradient noise, memory usage, and convergence behavior.",
                            "model_answer": "Batch Gradient Descent computes exact gradients over all N training samples per update, giving smooth convergence but high memory/latency on large datasets. Mini-Batch Gradient Descent uses b samples per step, offering fast vectorized hardware throughput and moderate gradient variance that aids convergence.",
                            "explanation": "Evaluated on trade-offs between sample size N, computational throughput, and step stability.",
                            "concept_tag": "gradient_descent",
                            "bloom_level": "Analyze",
                            "difficulty": "hard",
                            "marks": 2.0,
                        },
                    ],
                },
                {
                    "section_number": 2,
                    "module_title": "Module 2: Probabilistic Classification",
                    "title": "Logistic Regression, Cross-Entropy & Classification",
                    "duration_minutes": 25,
                    "bloom_level": "Apply",
                    "exam_importance": 9,
                    "introduction": (
                        "When target outcomes represent discrete categories rather than continuous quantities, linear MSE regression produces unbounded outputs and non-convex probability errors. "
                        "Logistic Regression resolves this by mapping linear log-odds through the sigmoid logistic function into calibrated probabilities in (0, 1) and training via Maximum Likelihood Estimation (Binary Cross-Entropy)."
                    ),
                    "learning_objectives": [
                        "Derive the sigmoid transformation and interpret linear outputs as log-odds.",
                        "Formulate Binary Cross-Entropy loss directly from Bernoulli Maximum Likelihood Estimation.",
                        "Construct linear decision boundaries and evaluate threshold trade-offs with Precision and Recall.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "Sigmoid Activation & Log-Odds Decision Boundaries",
                            "lesson_overview": "Understand how sigmoid squashes real logits into valid Bernoulli probabilities.",
                            "topics": [
                                {
                                    "tag": "sigmoid_function",
                                    "topic_title": "The Logistic Sigmoid & Linear Decision Hyperplane",
                                    "definition": "The logistic sigmoid sigma(z) = 1 / (1 + exp(-z)) maps any real logit z = theta^T x cleanly into the open probability interval (0, 1).",
                                    "detailed_explanation": (
                                        "In binary classification y in {0, 1}, we model P(y=1 | x; theta) = sigma(theta^T x). Inverting sigma gives log(p / (1 - p)) = theta^T x, meaning linear features directly parameterize log-odds. "
                                        "Setting classification threshold p >= 0.5 corresponds exactly to theta^T x >= 0, defining a linear hyperplane decision boundary. Sigmoid's smooth derivative sigma'(z) = sigma(z)(1 - sigma(z)) simplifies gradient computations cleanly."
                                    ),
                                    "step_by_step": [
                                        "Compute linear logit z = theta^T x + b.",
                                        "Apply p_hat = 1 / (1 + exp(-z)) to obtain calibrated probability.",
                                        "Threshold at tau (default 0.5, or tuned for cost sensitivity) to assign predicted label.",
                                    ],
                                    "technical_detail": "sigma(z) = 1 / (1 + exp(-z))\nDerivative: d/dz sigma(z) = sigma(z) * (1 - sigma(z))",
                                    "worked_example": "If z = theta^T x = 2.0, then sigma(2.0) = 1 / (1 + e^-2) = 1 / 1.1353 = 0.8808 (88.1% probability for positive class).",
                                    "practical_application": "Credit default scoring, medical triage risk probabilities, and click-through propensity prediction.",
                                }
                            ],
                        },
                        {
                            "lesson_number": 2,
                            "lesson_title": "Binary Cross-Entropy & MLE Optimization",
                            "lesson_overview": "Derive convex log-loss from Bernoulli likelihood and avoid vanishing sigmoid MSE gradients.",
                            "topics": [
                                {
                                    "tag": "cross_entropy_loss",
                                    "topic_title": "Log-Loss Derivation & Convex Optimization",
                                    "definition": "Binary Cross-Entropy L(y, p) = -[y log(p) + (1 - y) log(1 - p)] equals the negative log-likelihood of a Bernoulli probability model.",
                                    "detailed_explanation": (
                                        "Combining MSE with sigmoid creates a non-convex loss surface with flat saturated plateaus where gradients approach zero despite confident wrong predictions. "
                                        "By maximizing Bernoulli log-likelihood instead, negative log-loss strongly penalizes confident errors (as p -> 0 when y = 1, -log(p) -> infinity). Crucially, Cross-Entropy plus sigmoid is strictly convex and yields the clean linear gradient grad J(theta) = (1/N) X^T (p_hat - y)."
                                    ),
                                    "step_by_step": [
                                        "Write Bernoulli likelihood p^y (1-p)^(1-y) across independent samples.",
                                        "Take negative logarithm divided by N to obtain convex Binary Cross-Entropy loss.",
                                        "Update weights cleanly using gradient (1/N) X^T (sigma(X theta) - y).",
                                    ],
                                    "technical_detail": "L_BCE = -(1/N) * sum [ y^(i) log(p^(i)) + (1 - y^(i)) log(1 - p^(i)) ]\ngrad_theta L_BCE = (1/N) * X^T (sigma(X theta) - y)",
                                    "worked_example": "When true label y = 1 and predicted probability p = 0.9, loss = -ln(0.9) = 0.105. If confidently wrong with p = 0.01, loss spikes to -ln(0.01) = 4.605, applying strong corrective gradient.",
                                    "practical_application": "Training calibrated spam filters, churn classifiers, and softmax multi-class output layers.",
                                }
                            ],
                        },
                    ],
                    "practical_applications": ["Fraud detection probability calibration", "Clinical diagnosis likelihood models"],
                    "important_points": [
                        "Never pair sigmoid with MSE for logistic regression; Binary Cross-Entropy guarantees convexity.",
                        "Adjust decision threshold tau away from 0.5 when false negatives and false positives carry asymmetric costs.",
                    ],
                    "summary": "Logistic Regression marries linear log-odds with the sigmoid mapping and Binary Cross-Entropy log-loss, achieving convex optimization and well-calibrated classification probabilities.",
                    "short_summary": "Logistic Regression predicts class probabilities using the sigmoid activation trained under convex Binary Cross-Entropy loss.",
                    "practice_questions": [
                        {
                            "question": "Why does Binary Cross-Entropy maintain strong gradients even when a sigmoid classifier makes a very confident mistake?",
                            "hint": "Evaluate grad_z [-log(sigma(z))] = sigma(z) - 1.",
                            "answer_outline": "The log derivative cancels the vanishing sigma(z)*(1-sigma(z)) term, leaving a gradient linear in prediction error (p - y).",
                        }
                    ],
                    "references": ["Murphy, K. — Probabilistic Machine Learning: An Introduction (Ch. 10)"],
                    "exam_important_topics": ["Sigmoid Function", "Binary Cross-Entropy", "Log-Odds Hyperplane"],
                    "narration_script": (
                        "In this lecture, we transition from continuous regression to probabilistic classification using Logistic Regression. "
                        "Rather than predicting unbounded numbers, Logistic Regression transforms linear scores through the sigmoid function to output valid probabilities between zero and one. "
                        "Training with Binary Cross-Entropy preserves convexity and strongly penalizes confident misclassifications, producing reliable probability estimates for threshold-based decisions."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "What is the exact output range of the logistic sigmoid function sigma(z) for finite real inputs z?",
                            "options": ["Strictly between 0 and 1", "Between -1 and +1", "0 to +infinity", "-infinity to +infinity"],
                            "correct_answer": "Strictly between 0 and 1",
                            "explanation": "Since exp(-z) > 0, 1 / (1 + exp(-z)) strictly lies in (0, 1), modeling valid Bernoulli probabilities.",
                            "concept_tag": "sigmoid_function",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: Binary Cross-Entropy combined with a linear logit + sigmoid model forms a convex optimization objective.",
                            "options": ["True", "False"],
                            "correct_answer": "True",
                            "explanation": "Log-loss over linear parameters is convex, ensuring no spurious local minima.",
                            "concept_tag": "cross_entropy_loss",
                            "bloom_level": "Understand",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "In logistic regression, P(y=1|x) = 0.5 corresponds to linear logit z = theta^T x equal to ________.",
                            "correct_answer": "0",
                            "explanation": "sigma(0) = 1 / (1 + 1) = 0.5.",
                            "concept_tag": "sigmoid_function",
                            "bloom_level": "Apply",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "short_answer",
                            "question_text": "Explain why Mean Squared Error is unsuitable compared to Binary Cross-Entropy when training a sigmoid classifier.",
                            "model_answer": "MSE with sigmoid creates a non-convex loss surface with flat saturated regions where small derivatives sigma(z)(1-sigma(z)) cause slow learning on confident mistakes. Cross-Entropy is convex and yields clean error-proportional gradients (p - y).",
                            "explanation": "Checks convexity and gradient saturation understanding.",
                            "concept_tag": "cross_entropy_loss",
                            "bloom_level": "Analyze",
                            "difficulty": "hard",
                            "marks": 2.0,
                        },
                    ],
                },
                {
                    "section_number": 3,
                    "module_title": "Module 3: Generalization & Evaluation",
                    "title": "Regularization, Bias-Variance Tradeoff & Evaluation",
                    "duration_minutes": 25,
                    "bloom_level": "Evaluate",
                    "exam_importance": 10,
                    "introduction": (
                        "Achieving near-zero error on a training corpus is trivial if a complex model memorizes noise. "
                        "True ML engineering balances approximation capacity against variance through L1/L2 regularization, cross-validation, and class-imbalance-aware Precision/Recall/F1 metrics."
                    ),
                    "learning_objectives": [
                        "Decompose expected prediction error into squared Bias, Variance, and irreducible noise.",
                        "Contrast L2 Ridge shrinkage against L1 Lasso sparse feature selection.",
                        "Select Precision, Recall, and ROC-AUC appropriately for imbalanced real-world classification.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "Bias-Variance & Regularization Penalties",
                            "lesson_overview": "Control model complexity systematically using weight decay and sparsity.",
                            "topics": [
                                {
                                    "tag": "l2_regularization",
                                    "topic_title": "L1 Lasso vs L2 Ridge Regularization",
                                    "definition": "Regularization adds complexity penalty lambda * ||w|| to the empirical loss, constraining hypothesis magnitude to prevent overfitting.",
                                    "detailed_explanation": (
                                        "Total expected test error decomposes into Bias^2 + Variance + Noise. High-bias models underfit systematic patterns; high-variance models overfit sampling fluctuations. "
                                        "L2 Ridge penalty (lambda * ||theta||_2^2) shrinks all non-bias parameters smoothly toward zero, stabilizing collinear inputs. L1 Lasso penalty (lambda * ||theta||_1) creates diamond-shaped constraint corners that drive irrelevant feature weights identically to zero, performing automatic embedded feature selection."
                                    ),
                                    "step_by_step": [
                                        "Exclude intercept term theta_0 from regularization penalty.",
                                        "Split data via k-fold Cross-Validation to tune hyperparameter lambda safely.",
                                        "Compare training vs validation loss curves to verify variance reduction.",
                                    ],
                                    "technical_detail": "J_Ridge(theta) = J(theta) + lambda * sum_{j>=1} theta_j^2\nJ_Lasso(theta) = J(theta) + lambda * sum_{j>=1} |theta_j|",
                                    "worked_example": "With 20 correlated sensors and only 4 predictive variables, increasing L1 lambda zeros out the 16 noisy weights cleanly while retaining predictive coefficients.",
                                    "practical_application": "Genomic biomarker selection (L1) and high-dimensional linear models (L2 weight decay).",
                                }
                            ],
                        },
                        {
                            "lesson_number": 2,
                            "lesson_title": "Evaluation Beyond Naive Accuracy",
                            "lesson_overview": "Measure asymmetric clinical/fraud performance cleanly via Precision, Recall & F1.",
                            "topics": [
                                {
                                    "tag": "precision_recall",
                                    "topic_title": "Confusion Matrix, Precision, Recall & F1-Score",
                                    "definition": "Precision = TP/(TP+FP) measures positive prediction reliability, while Recall = TP/(TP+FN) measures true positive capture rate.",
                                    "detailed_explanation": (
                                        "On datasets where 99% of events are negative (e.g., credit fraud or rare disease screening), predicting all-negative achieves 99% accuracy yet fails completely. "
                                        "Precision tracks how many flagged positives are genuinely positive; Recall tracks what fraction of real positives were detected. Their harmonic mean F1 = 2*(P*R)/(P+R) penalizes extreme imbalance between the two."
                                    ),
                                    "step_by_step": [
                                        "Tabulate TP, FP, FN, and TN counts on a held-out test split.",
                                        "Compute Precision and Recall separately alongside F1 harmonic mean.",
                                        "Plot Precision-Recall and ROC curves across classification thresholds.",
                                    ],
                                    "technical_detail": "Precision = TP / (TP + FP)\nRecall = TP / (TP + FN)\nF1 = 2 * Precision * Recall / (Precision + Recall)",
                                    "worked_example": "If fraud detector flags 50 transactions with 40 true frauds (FP=10) and misses 10 real frauds (FN=10), Precision = 40/50 = 0.80, Recall = 40/50 = 0.80, F1 = 0.80.",
                                    "practical_application": "Disease screening optimization (high Recall priority) vs spam filtering (high Precision priority).",
                                }
                            ],
                        },
                    ],
                    "practical_applications": ["Preventing overfitting in production models", "Medical screening sensitivity calibration"],
                    "important_points": [
                        "Never select regularization hyperparameter lambda using the test set; use validation / k-fold CV.",
                        "Accuracy misleads whenever class distributions are skewed.",
                    ],
                    "summary": "Regularization constrains hypothesis variance via L1/L2 penalties while Precision, Recall, and F1 measure true operational effectiveness under class imbalance.",
                    "short_summary": "L1/L2 regularization balances bias and variance, while Precision, Recall, and F1 accurately evaluate imbalanced classifiers.",
                    "practice_questions": [
                        {
                            "question": "Why does L1 regularization induce sparse weights whereas L2 distributes shrinkage across correlated weights?",
                            "hint": "Compare subgradient constant magnitude of |w| near zero vs diminishing 2w slope.",
                            "answer_outline": "L1 has constant slope +-lambda toward zero until hitting 0, producing corner solutions; L2 gradient 2*lambda*w shrinks proportionally smaller near zero.",
                        }
                    ],
                    "references": ["Goodfellow, Bengio & Courville — Deep Learning (Ch. 5 & 7)"],
                    "exam_important_topics": ["Bias-Variance Tradeoff", "L1 vs L2 Regularization", "Precision & Recall"],
                    "narration_script": (
                        "In this final module, we tackle model generalization and honest performance assessment. High variance models memorize training noise and fail on unseen samples. "
                        "Adding L2 or L1 regularization penalties limits parameter norms cleanly, with L1 producing sparse feature selection. Finally, on imbalanced classification tasks, Precision, Recall, and F1-Score replace misleading raw accuracy."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "Which regularization penalty naturally drives irrelevant feature weights identically to zero?",
                            "options": ["L1 (Lasso) Regularization", "L2 (Ridge) Regularization", "Unregularized OLS", "Feature Standardization"],
                            "correct_answer": "L1 (Lasso) Regularization",
                            "explanation": "The |theta_j| diamond constraint corners intersect level sets on coordinate axes, creating sparsity.",
                            "concept_tag": "l2_regularization",
                            "bloom_level": "Understand",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "mcq",
                            "question_text": "In a dataset with 99.5% healthy patients and 0.5% rare disease cases, which metrics evaluate detection quality meaningfully?",
                            "options": ["Precision, Recall, and F1-Score", "Training Accuracy alone", "R-squared residual score", "Number of model weights"],
                            "correct_answer": "Precision, Recall, and F1-Score",
                            "explanation": "A trivial majority classifier gets 99.5% accuracy while catching 0% disease cases; Precision and Recall expose minority-class capture.",
                            "concept_tag": "precision_recall",
                            "bloom_level": "Apply",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: Increasing the regularization strength lambda lowers model variance while generally increasing model bias.",
                            "options": ["True", "False"],
                            "correct_answer": "True",
                            "explanation": "Stronger constraints restrict hypothesis flexibility, reducing variance at the expense of higher bias.",
                            "concept_tag": "l2_regularization",
                            "bloom_level": "Evaluate",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "Recall is defined mathematically as TP / (TP + ________).",
                            "correct_answer": "FN",
                            "explanation": "Recall measures true positives out of all actual positives (TP + False Negatives).",
                            "concept_tag": "precision_recall",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                    ],
                },
            ],
        },
        {
            "slug": "dist-201",
            "teacher_email": "teacher.alan@eduai.edu",
            "title": "Distributed Systems & Cloud Architecture",
            "description": "Engineering fault-tolerant distributed clusters covering consensus protocols (Raft), quorum replication, vector clocks, and CAP/PACELC consistency trade-offs.",
            "subject_domain": "Distributed Systems & Cloud Computing",
            "academic_level": "Graduate / Senior",
            "semester_or_year": "Semester 7",
            "teaching_style": "Formal State Machine Specification & Systems Design Trade-offs",
            "duration_hours": 10.0,
            "sections": [
                {
                    "section_number": 1,
                    "module_title": "Module 1: Consensus & Replication",
                    "title": "Consensus Protocols & State Machine Replication",
                    "duration_minutes": 25,
                    "bloom_level": "Analyze",
                    "exam_importance": 10,
                    "introduction": (
                        "Single-node databases fail catastrophically when disks corrupt or racks lose power. Replicating state deterministically across independent machines ensures availability, yet unreliable asynchronous networks drop, delay, and reorder messages. "
                        "Consensus protocols such as Raft and Paxos allow clusters to agree sequentially on a replicated log so every non-faulty replica applies identical state transitions in identical order, surviving up to F crash failures with 2F + 1 nodes."
                    ),
                    "learning_objectives": [
                        "Explain Replicated State Machine (RSM) invariants and why majority quorums prevent split-brain writes.",
                        "Trace Raft leader election, randomized election timeouts, term monotonicity, and log matching.",
                        "Analyze safety vs liveness properties during asymmetric network partitions.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "Quorum Consensus & Split-Brain Prevention",
                            "lesson_overview": "Understand majority intersections and term epochs in crash-fault-tolerant replication.",
                            "topics": [
                                {
                                    "tag": "quorum_intersection",
                                    "topic_title": "Quorum Intersection & Majority Fault Tolerance",
                                    "definition": "A quorum Q in an N-node cluster requires at least floor(N/2) + 1 votes, ensuring any two quorums share at least one overlapping node.",
                                    "detailed_explanation": (
                                        "When a network splits an N-node cluster into disjoint partitions, if both halves could elect independent leaders and accept client writes, permanent state divergence (split-brain) would occur. "
                                        "By requiring a strict majority quorum Q > N/2 for both leader elections and log entry commits, at most ONE partition can possess a majority at any instant. Furthermore, every newly elected leader's quorum is mathematically guaranteed to overlap with at least one node that witnessed the previous committed entry, preserving log durability across crashes."
                                    ),
                                    "step_by_step": [
                                        "Provision N = 2F + 1 replicas to tolerate F simultaneous crash/partition faults.",
                                        "Require Q = F + 1 acknowledgments before marking any AppendEntries write committed.",
                                        "Increment monotonic logical term number whenever a candidate initiates an election.",
                                    ],
                                    "technical_detail": "Fault Tolerance Bound: N = 2F + 1, Quorum Q = F + 1\nExample: 5-node etcd/Raft cluster tolerates F = 2 node failures with quorum = 3.",
                                    "worked_example": "In a 5-node Raft cluster split into {N1, N2} and {N3, N4, N5}, only the 3-node partition meets quorum 3. {N1, N2} stalls reads/writes requiring linearizable consensus until healed, guaranteeing zero conflicting histories.",
                                    "practical_application": "etcd (Kubernetes control plane), Consul, CockroachDB transaction coordinators, and ZooKeeper.",
                                }
                            ],
                        },
                        {
                            "lesson_number": 2,
                            "lesson_title": "Raft Leader Election & Log Replication",
                            "lesson_overview": "Walk through Follower/Candidate/Leader roles, term rules, and AppendEntries consistency checks.",
                            "topics": [
                                {
                                    "tag": "raft_consensus",
                                    "topic_title": "Raft Election Safety & Log Matching Invariant",
                                    "definition": "Raft decomposes consensus into Leader Election, Log Replication, and Safety using monotonic terms and randomized election timeouts.",
                                    "detailed_explanation": (
                                        "Every Raft node exists in Follower, Candidate, or Leader state. Followers passively receive periodic AppendEntries heartbeats. If a follower's randomized timeout (e.g., 150-300ms) expires without heartbeat, it increments its current term, votes for itself, and broadcasts RequestVote RPCs. "
                                        "Randomized timeouts break livelock symmetry during split votes. During replication, RequestVote enforces log up-to-dateness (higher lastLogTerm or equal term with >= lastLogIndex) so any candidate lacking committed entries cannot win election. Leaders include prevLogIndex and prevLogTerm in AppendEntries to repair lagging follower logs inductively."
                                    ),
                                    "step_by_step": [
                                        "Candidate increments currentTerm and transitions to Candidate state.",
                                        "Candidate requests votes; voters grant vote only if term >= currentTerm and candidate log is at least as up-to-date.",
                                        "Upon winning majority votes, new Leader replicates entries via AppendEntries RPCs.",
                                        "Leader advances commitIndex once majority replicas store entry from current term.",
                                    ],
                                    "technical_detail": "if prevLogIndex matches follower term:\n    append entries & advance commitIndex\nelse:\n    follower rejects; leader decrements nextIndex and retries",
                                    "worked_example": "Node A wins term 4 with 3/5 votes, writes command 'SET x=7' at index 12. Once nodes B and C persist index 12, quorum (3/5) is met, commitIndex moves to 12, and all replicas apply 'SET x=7' to state machine.",
                                    "practical_application": "Distributed key-value metadata stores requiring strong linearizability.",
                                }
                            ],
                        },
                    ],
                    "practical_applications": ["Kubernetes etcd metadata store", "Geo-replicated NewSQL Spanner/CockroachDB shards"],
                    "important_points": [
                        "Raft enforces Safety (never return wrong committed state) always, and Liveness when a majority is connected.",
                        "A leader must NEVER immediately commit entries from an older term purely by counting replicas without committing an entry from its current term.",
                    ],
                    "summary": "Consensus via State Machine Replication guarantees strong linearizability across unreliable networks by combining strict majority quorums, monotonic term numbers, and inductive log-matching checks in protocols like Raft.",
                    "short_summary": "State Machine Replication achieves fault-tolerant consensus using majority quorums (2F+1), Raft leader elections, and log-matching checks.",
                    "practice_questions": [
                        {
                            "question": "Why does Raft use randomized election timeouts across followers?",
                            "hint": "Consider two followers waking simultaneously with identical timers.",
                            "answer_outline": "Randomized timeouts prevent synchronized candidates from repeatedly splitting votes indefinitely, enabling one candidate to gather majority votes cleanly.",
                        }
                    ],
                    "references": ["Ongaro & Ousterhout — In Search of an Understandable Consensus Algorithm (Raft, USENIX ATC 2014)"],
                    "exam_important_topics": ["Majority Quorums (2F+1)", "Raft Leader Election", "Split-Brain Prevention"],
                    "narration_script": (
                        "Welcome to Consensus Protocols and State Machine Replication. Distributed clusters replicate data across machines so single hardware failures do not stop service. "
                        "However, network partitions create the dangerous risk of split-brain divergence. Consensus protocols such as Raft solve this using strict majority quorums of F plus 1 nodes inside a 2F plus 1 cluster, monotonic logical terms, and inductive log-matching checks to ensure every healthy replica executes the exact same command sequence."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "What is the minimum number of replicas N required in Raft to tolerate F = 2 simultaneous node crash failures?",
                            "options": ["5 nodes", "3 nodes", "4 nodes", "2 nodes"],
                            "correct_answer": "5 nodes",
                            "explanation": "Consensus requires N = 2F + 1 nodes so remaining healthy nodes (5 - 2 = 3) still form a strict majority quorum (> 2.5).",
                            "concept_tag": "quorum_intersection",
                            "bloom_level": "Apply",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "mcq",
                            "question_text": "How does Raft prevent a lagging node that missed recently committed entries from winning a leader election?",
                            "options": [
                                "Voters reject RequestVote if the candidate's last log term/index is behind their own",
                                "Only Node 1 is allowed to ever act as Leader",
                                "Voters delete uncommitted logs before voting",
                                "Clients decide which server has the newest log",
                            ],
                            "correct_answer": "Voters reject RequestVote if the candidate's last log term/index is behind their own",
                            "explanation": "Raft's election restriction guarantees the elected leader contains all committed entries from any prior majority.",
                            "concept_tag": "raft_consensus",
                            "bloom_level": "Analyze",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: In a 5-node Raft cluster split into partitions of 2 and 3 nodes, both partitions can independently accept committed linearizable writes.",
                            "options": ["True", "False"],
                            "correct_answer": "False",
                            "explanation": "Only the 3-node partition reaches majority quorum (3/5); the 2-node minority stalls safely to prevent split-brain.",
                            "concept_tag": "quorum_intersection",
                            "bloom_level": "Evaluate",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "To break repeated split-vote ties during Raft leader elections, followers configure ________ election timeouts.",
                            "correct_answer": "randomized",
                            "explanation": "Randomized timers (typically 150-300 ms) allow one candidate to acquire majority votes before others time out.",
                            "concept_tag": "raft_consensus",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "short_answer",
                            "question_text": "Explain what Split-Brain means in distributed storage and how strict majority quorums eliminate it.",
                            "model_answer": "Split-Brain occurs when two disconnected partitions both accept independent client writes, causing conflicting states. Majority quorums require > N/2 acknowledgments, mathematically ensuring at most one partition can overlap majority and commit writes at any time.",
                            "explanation": "Evaluates understanding of partition intersection math.",
                            "concept_tag": "quorum_intersection",
                            "bloom_level": "Evaluate",
                            "difficulty": "hard",
                            "marks": 2.0,
                        },
                    ],
                },
                {
                    "section_number": 2,
                    "module_title": "Module 2: Consistency Models & CAP",
                    "title": "Consistency Models, Vector Clocks & CAP Theorem",
                    "duration_minutes": 25,
                    "bloom_level": "Evaluate",
                    "exam_importance": 9,
                    "introduction": (
                        "Not every distributed application can afford synchronous cross-continent consensus latency on every read and write. "
                        "In this chapter, we examine the spectrum from strict Linearizability to Eventual Consistency, prove Brewer's CAP Theorem under network partitions, and apply logical Vector Clocks to detect concurrent causal conflicts."
                    ),
                    "learning_objectives": [
                        "Contrast Linearizability, Sequential Consistency, Causal Consistency, and Eventual Consistency.",
                        "Apply CAP and PACELC frameworks cleanly to modern storage systems.",
                        "Detect causal ordering vs concurrent conflicts using Lamport and Vector Clocks.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "CAP Theorem & Consistency Spectrum",
                            "lesson_overview": "Reason precisely about Consistency vs Availability during network partitions.",
                            "topics": [
                                {
                                    "tag": "cap_theorem",
                                    "topic_title": "CAP Theorem & CP vs AP Design Trade-offs",
                                    "definition": "The CAP Theorem states that in the presence of a network Partition (P), a distributed data store must choose between Linearizable Consistency (C) and 100% Availability (A).",
                                    "detailed_explanation": (
                                        "Because asynchronous networks inevitably suffer dropped packets and router partitions (P), designers cannot realistically drop P. Under a partition, either a node refuses/blocks writes until quorum connectivity returns (CP systems like Spanner, etcd, ZooKeeper) OR accepts writes locally and reconciles conflicting versions asynchronously after healing (AP systems like Dynamo, Cassandra with ONE quorum). Even without partitions, the PACELC extension observes a fundamental latency vs consistency trade-off (E -> L vs C)."
                                    ),
                                    "step_by_step": [
                                        "Classify workload criticality: financial ledgers/locks require CP; shopping carts/metrics often prefer AP.",
                                        "Check R + W > N (sloppy vs strict quorum reads/writes) for tunable consistency.",
                                        "Define deterministic conflict resolution (CRDTs or LWW) for AP systems.",
                                    ],
                                    "technical_detail": "Quorum Overlap Rule: R + W > N guarantees read quorum intersects latest write quorum",
                                    "worked_example": "With N=3 replicas, setting W=2 and R=2 satisfies 2+2 > 3 (strict overlap). Setting W=1, R=1 prioritizes low latency (AP) but risks stale reads.",
                                    "practical_application": "Selecting DynamoDB/Cassandra vs CockroachDB/etcd based on SLA consistency guarantees.",
                                }
                            ],
                        }
                    ],
                    "practical_applications": ["Conflict-free Replicated Data Types (CRDTs) in collaborative editors", "Tunable read/write quorums in Cassandra"],
                    "important_points": [
                        "CAP specifically refers to Linearizability (atomic C) + total availability on non-failing nodes, NOT ACID transactions.",
                        "Eventual consistency still requires deterministic conflict resolution when concurrent writes occur.",
                    ],
                    "summary": "Understanding CAP and tunable quorums R + W > N enables distributed architects to choose consciously between strict linearizable CP safety and low-latency high-availability AP architectures.",
                    "short_summary": "Under network partitions, distributed stores trade linearizable Consistency (CP) against 100% Availability (AP) using tunable quorums R+W > N.",
                    "practice_questions": [
                        {
                            "question": "If a 5-replica Dynamo-style cluster configures W = 2, what minimum R guarantees overlapping latest writes?",
                            "hint": "Apply R + W > N.",
                            "answer_outline": "R + 2 > 5 implies R >= 4.",
                        }
                    ],
                    "references": ["Kleppmann, M. — Designing Data-Intensive Applications (Ch. 7 & 9)"],
                    "exam_important_topics": ["CAP Theorem", "Quorum R+W>N", "Linearizability vs Eventual Consistency"],
                    "narration_script": (
                        "Welcome to Consistency Models and the CAP Theorem. Distributed architects constantly navigate the tension between strong single-copy consistency and uninterrupted availability. "
                        "When network partitions strike, a system either preserves linearizability by rejecting minority operations, or stays available by accepting divergent local writes. Applying the quorum rule R plus W greater than N lets engineers tune this balance systematically."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "In an N = 5 Dynamo-style replicated store with write quorum W = 2, what minimum read quorum R ensures strict quorum overlap?",
                            "options": ["R = 4", "R = 2", "R = 3", "R = 1"],
                            "correct_answer": "R = 4",
                            "explanation": "Strict overlap requires R + W > N, so R + 2 > 5 gives R = 4.",
                            "concept_tag": "cap_theorem",
                            "bloom_level": "Apply",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: When no network partition is active, a distributed database can provide both linearizability and availability (though cross-DC replication still trades latency for consistency per PACELC).",
                            "options": ["True", "False"],
                            "correct_answer": "True",
                            "explanation": "CAP forces a hard C-vs-A sacrifice only while partitioned; PACELC highlights normal-operation latency trade-offs.",
                            "concept_tag": "cap_theorem",
                            "bloom_level": "Understand",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "A storage system that refuses minority writes during a network split in order to maintain linearizability is categorized as a ________ system.",
                            "correct_answer": "CP",
                            "explanation": "CP prioritizes Consistency under Partitioning over Availability.",
                            "concept_tag": "cap_theorem",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                    ],
                },
            ],
        },
        {
            "slug": "algo-101",
            "teacher_email": "teacher.ada@eduai.edu",
            "title": "Applied Algorithms & Computational Complexity",
            "description": "Algorithm design paradigms covering dynamic programming recurrences, greedy exchange proofs, graph shortest paths, and NP-completeness reductions.",
            "subject_domain": "Computer Science & Algorithms",
            "academic_level": "Undergraduate",
            "semester_or_year": "Semester 4",
            "teaching_style": "Mathematical Induction & Complexity Bound Analysis",
            "duration_hours": 10.0,
            "sections": [
                {
                    "section_number": 1,
                    "module_title": "Module 1: Dynamic Programming Paradigms",
                    "title": "Dynamic Programming & Optimal Substructure",
                    "duration_minutes": 25,
                    "bloom_level": "Analyze",
                    "exam_importance": 10,
                    "introduction": (
                        "Naive divide-and-conquer recursion often re-evaluates identical subproblems exponentially many times. Dynamic Programming (DP) transforms exponential searches into polynomial algorithms by identifying Optimal Substructure and Overlapping Subproblems, caching sub-solutions via top-down memoization or bottom-up topological tabulation."
                    ),
                    "learning_objectives": [
                        "Identify Optimal Substructure and Overlapping Subproblems rigorously.",
                        "Formulate clean DP state definitions, recurrence relations, and base cases.",
                        "Compare top-down memoization with bottom-up space-optimized tabulation.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "DP State Formulation & Optimal Substructure",
                            "lesson_overview": "Move systematically from recursive branching trees to polynomial DP tables.",
                            "topics": [
                                {
                                    "tag": "optimal_substructure",
                                    "topic_title": "Memoization vs Tabulation in 0/1 Knapsack & LCS",
                                    "definition": "A problem exhibits Optimal Substructure when an optimal global solution contains optimal solutions to its independent or ordered subproblems, paired with Overlapping Subproblems that recur across branches.",
                                    "detailed_explanation": (
                                        "In 0/1 Knapsack with capacity W and n items (value v_i, weight w_i), naive branching tries 2^n subsets. Defining dp[i][c] as the maximum value attainable using prefix items 1..i within capacity c shrinks the distinct state count to O(nW). Each transition decides between skipping item i (dp[i-1][c]) or taking item i when w_i <= c (v_i + dp[i-1][c - w_i]). Bottom-up iteration even compresses table space from O(nW) down to O(W) by iterating c descending."
                                    ),
                                    "step_by_step": [
                                        "Define unambiguous DP state parameters capturing all decision dependencies.",
                                        "Write the Bellman recurrence combining subproblem optima plus base cases.",
                                        "Check topological evaluation order (or memoize recursively) to avoid cyclic dependencies.",
                                        "Derive both asymptotic time O(#states * transition) and space complexity.",
                                    ],
                                    "technical_detail": "dp[c] = max(dp[c], value[i] + dp[c - weight[i]])  # c from W down to weight[i]",
                                    "worked_example": "Capacity W=5, items (w=2,v=3), (w=3,v=4), (w=4,v=5). Evaluating dp[0..5] yields dp[5] = 7 by selecting items 1 and 2 (weight 2+3=5, value 3+4=7).",
                                    "practical_application": "DNA sequence alignment (Needleman-Wunsch/LCS), compiler instruction scheduling, and network routing.",
                                }
                            ],
                        }
                    ],
                    "practical_applications": ["Bioinformatics sequence alignment", "Financial portfolio discrete allocation"],
                    "important_points": [
                        "Always verify whether greedy fails on edge cases (e.g., 0/1 Knapsack value-per-weight greedy fails) before omitting DP.",
                        "In 1D space-compressed 0/1 Knapsack, iterate capacity backwards (W down to w_i) so items aren't reused infinitely.",
                    ],
                    "summary": "Dynamic Programming achieves polynomial efficiency over exponential search trees whenever Optimal Substructure and Overlapping Subproblems allow state transitions over a DAG of subproblems.",
                    "short_summary": "Dynamic Programming avoids exponential recomputation by memoizing overlapping subproblems that satisfy Optimal Substructure.",
                    "practice_questions": [
                        {
                            "question": "Why must capacity c iterate from W down to weight[i] in 1D space-optimized 0/1 Knapsack?",
                            "hint": "Trace what happens to dp[c - weight[i]] if c increases from 0 upward.",
                            "answer_outline": "Iterating upward overwrites earlier states from the current row i, allowing item i to be picked multiple times (Unbounded Knapsack). Downward iteration reads strictly from row i-1.",
                        }
                    ],
                    "references": ["Cormen, Leiserson, Rivest & Stein (CLRS) — Introduction to Algorithms (Ch. 15)"],
                    "exam_important_topics": ["Optimal Substructure", "0/1 Knapsack Recurrence", "Memoization vs Tabulation"],
                    "narration_script": (
                        "Welcome to Dynamic Programming and Optimal Substructure. When recursive branching repeatedly solves identical subproblems, caching intermediate answers drops exponential runtimes down to polynomial tables. "
                        "By defining crisp state invariants, Bellman recurrences, and base cases—exemplified in 0/1 Knapsack and Longest Common Subsequence—we turn intractable brute force into clean, space-optimized iterative algorithms."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "What two structural properties justify applying Dynamic Programming to an optimization problem?",
                            "options": [
                                "Optimal Substructure and Overlapping Subproblems",
                                "Sorted Input Order and Hashing Collisions",
                                "Randomized Pivots and In-Place Swapping",
                                "Constant Degree Graphs and Directed Cycles",
                            ],
                            "correct_answer": "Optimal Substructure and Overlapping Subproblems",
                            "explanation": "Optimal Substructure allows recursive composition of optima, while Overlapping Subproblems make caching profitable.",
                            "concept_tag": "optimal_substructure",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "mcq",
                            "question_text": "What is the time complexity of standard Longest Common Subsequence (LCS) Dynamic Programming on strings of lengths m and n?",
                            "options": ["O(m * n)", "O(m + n)", "O(2^(m+n))", "O(n log m)"],
                            "correct_answer": "O(m * n)",
                            "explanation": "The 2D DP table contains (m+1)*(n+1) states with O(1) transition work per cell.",
                            "concept_tag": "optimal_substructure",
                            "bloom_level": "Understand",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: In 0/1 Knapsack, selecting items purely in descending order of value-to-weight ratio always produces the optimal total value.",
                            "options": ["True", "False"],
                            "correct_answer": "False",
                            "explanation": "Greedy value/weight works for Fractional Knapsack, NOT discrete 0/1 Knapsack.",
                            "concept_tag": "optimal_substructure",
                            "bloom_level": "Analyze",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "Top-down recursive DP that caches computed subproblem states in a dictionary or table is known as ________.",
                            "correct_answer": "memoization",
                            "explanation": "Memoization stores recursive subproblem outputs to prevent duplicate recursive calls.",
                            "concept_tag": "optimal_substructure",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "short_answer",
                            "question_text": "Compare Top-Down Memoization and Bottom-Up Tabulation in Dynamic Programming, noting recursion stack and cache efficiency.",
                            "model_answer": "Top-down memoization evaluates only reachable subproblems lazily via recursion plus caching, risking recursion depth stack overflow on deep chains. Bottom-up tabulation computes states iteratively in topological order with zero call overhead and enables 1D space rolling compression.",
                            "explanation": "Evaluates call-stack trade-offs vs lazy state traversal.",
                            "concept_tag": "optimal_substructure",
                            "bloom_level": "Evaluate",
                            "difficulty": "hard",
                            "marks": 2.0,
                        },
                    ],
                },
            ],
        },
        {
            "slug": "dbms-101",
            "teacher_email": "teacher.ada@eduai.edu",
            "title": "Database Management Systems & Indexing",
            "description": "Core relational database engineering spanning schema normalization (1NF–BCNF), B+ tree index storage structures, query optimization, and ACID concurrency control.",
            "subject_domain": "Computer Science & Databases",
            "academic_level": "Undergraduate",
            "semester_or_year": "Semester 4",
            "teaching_style": "Formal Relational Theory + Practical SQL Schema & Trace Design",
            "duration_hours": 10.0,
            "sections": [
                {
                    "section_number": 1,
                    "module_title": "Module 1: Relational Schema Design",
                    "title": "Functional Dependencies & Normalization (1NF–3NF, BCNF)",
                    "duration_minutes": 25,
                    "bloom_level": "Apply",
                    "exam_importance": 10,
                    "introduction": (
                        "Poorly structured relational tables duplicate attributes redundantly across rows, leading to insertion, deletion, and update anomalies. "
                        "Normalization decomposes unrefined tables systematically using Functional Dependencies (X -> Y) into lossless, dependency-preserving normal forms (1NF, 2NF, 3NF, and Boyce-Codd Normal Form)."
                    ),
                    "learning_objectives": [
                        "Compute attribute closures X+ and identify all candidate keys from functional dependencies.",
                        "Eliminate repeating groups (1NF), partial dependencies (2NF), and transitive dependencies (3NF).",
                        "Verify lossless-join decomposition before splitting tables in SQL schemas.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "1NF, 2NF, and 3NF Decomposition Workflow",
                            "lesson_overview": "Eliminate redundancy anomalies systematically using candidate key analysis.",
                            "topics": [
                                {
                                    "tag": "relational_normalization",
                                    "topic_title": "Normal Forms (1NF -> 2NF -> 3NF -> BCNF)",
                                    "definition": "A relation is in 3NF if for every nontrivial functional dependency X -> A, either X is a superkey or A is a prime attribute (part of some candidate key).",
                                    "detailed_explanation": (
                                        "1NF requires every column cell to store atomic indivisible values rather than nested lists. "
                                        "2NF eliminates partial dependencies where a non-prime attribute depends on only a proper subset of a composite candidate key (e.g., course_id -> course_title when key is (student_id, course_id)). "
                                        "3NF eliminates transitive dependencies (X -> Y -> Z where Y is not a superkey and Z is non-prime). BCNF strengthens 3NF further by demanding the left-hand side X of every nontrivial dependency X -> Y be a superkey."
                                    ),
                                    "step_by_step": [
                                        "Find minimal cover of functional dependencies and compute candidate keys via closure X+.",
                                        "Flatten any multi-valued fields to satisfy 1NF.",
                                        "Split partial key dependencies out into separate tables for 2NF.",
                                        "Decompose transitive non-prime -> non-prime dependencies for 3NF.",
                                    ],
                                    "technical_detail": "CREATE TABLE Course (\n  course_id VARCHAR(16) PRIMARY KEY,\n  course_title VARCHAR(120) NOT NULL\n);\nCREATE TABLE Enrollment (\n  student_id INT, course_id VARCHAR(16), grade CHAR(2),\n  PRIMARY KEY (student_id, course_id)\n);",
                                    "worked_example": "Given R(sid, cid, sname, grade) with sid -> sname and (sid, cid) -> grade: sid -> sname violates 2NF because sid is a proper subset of key (sid, cid). Decompose cleanly into Student(sid, sname) and Enrollment(sid, cid, grade) with lossless join on sid.",
                                    "practical_application": "Transactional OLTP banking, university ERP registries, and e-commerce inventory schemas.",
                                }
                            ],
                        }
                    ],
                    "practical_applications": ["Eliminating inconsistent duplicate customer addresses in ERP databases", "Designing clean foreign-key OLTP tables"],
                    "important_points": [
                        "Every decomposition MUST satisfy the Lossless Join property so natural joins do not fabricate spurious tuples.",
                        "Any relation in 2NF with a single-attribute candidate key automatically avoids partial dependencies.",
                    ],
                    "summary": "Relational normalization eliminates update anomalies step-by-step from atomic 1NF through 2NF partial-dependency removal and 3NF/BCNF superkey enforcement.",
                    "short_summary": "Normalization decomposes tables into 1NF, 2NF, 3NF, and BCNF using functional dependencies to remove update anomalies losslessly.",
                    "practice_questions": [
                        {
                            "question": "Decompose R(emp_id, dept_id, dept_name, salary) with emp_id -> (dept_id, salary) and dept_id -> dept_name into 3NF.",
                            "hint": "Check whether emp_id -> dept_id -> dept_name is transitive.",
                            "answer_outline": "Split into Employee(emp_id, dept_id, salary) and Department(dept_id, dept_name).",
                        }
                    ],
                    "references": ["Silberschatz, Korth & Sudarshan — Database System Concepts (Ch. 7)"],
                    "exam_important_topics": ["Candidate Key Closure", "2NF Partial Dependency", "3NF & BCNF Rules"],
                    "narration_script": (
                        "Welcome to Functional Dependencies and Relational Normalization. Redundant table schemas create severe insertion and update anomalies. "
                        "By computing candidate key closures and checking functional dependencies step by step—first enforcing atomic 1NF columns, removing partial key dependencies for 2NF, and eliminating transitive dependencies for 3NF and BCNF—engineers build clean, lossless transactional schemas."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "Which anomaly violation defines a failure of Second Normal Form (2NF)?",
                            "options": [
                                "A non-prime attribute depends on a proper subset of a composite candidate key",
                                "A table lacks a foreign key constraint",
                                "Numeric columns are stored as integers",
                                "Rows are unsorted on disk",
                            ],
                            "correct_answer": "A non-prime attribute depends on a proper subset of a composite candidate key",
                            "explanation": "2NF specifically forbids partial functional dependencies from proper subsets of composite candidate keys.",
                            "concept_tag": "relational_normalization",
                            "bloom_level": "Understand",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: Every relation in Boyce-Codd Normal Form (BCNF) is automatically in Third Normal Form (3NF).",
                            "options": ["True", "False"],
                            "correct_answer": "True",
                            "explanation": "BCNF is strictly stronger than 3NF because it forbids all nontrivial dependencies where the determinant X is not a superkey.",
                            "concept_tag": "relational_normalization",
                            "bloom_level": "Understand",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "When decomposing a relation R into R1 and R2, joining R1 and R2 must reproduce exact original rows without spurious tuples—this property is called ________ join.",
                            "correct_answer": "lossless",
                            "explanation": "A lossless-join decomposition guarantees zero fabricated tuples under natural join.",
                            "concept_tag": "relational_normalization",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "short_answer",
                            "question_text": "Explain the difference between a 2NF violation and a 3NF transitive dependency violation using a concrete table attribute example.",
                            "model_answer": "A 2NF violation occurs when a non-prime attribute depends on part of a composite key (e.g., (student_id, course_id) -> course_name via course_id). A 3NF transitive violation occurs when non-prime attributes form a chain PK -> A -> B (e.g., emp_id -> dept_id -> dept_name).",
                            "explanation": "Tests distinction between partial vs transitive functional dependencies.",
                            "concept_tag": "relational_normalization",
                            "bloom_level": "Analyze",
                            "difficulty": "hard",
                            "marks": 2.0,
                        },
                    ],
                },
                {
                    "section_number": 2,
                    "module_title": "Module 2: Storage & Concurrency",
                    "title": "B+ Tree Indexing & ACID Transaction Concurrency",
                    "duration_minutes": 25,
                    "bloom_level": "Analyze",
                    "exam_importance": 9,
                    "introduction": (
                        "Full-table sequential disk scans degrade linearly O(N) on multi-gigabyte relations. Balanced B+ tree indexes keep lookups logarithmic in page I/Os while supporting fast range scans across linked leaf pages. Alongside fast retrieval, concurrent transactions enforce ACID isolation via locking and MVCC."
                    ),
                    "learning_objectives": [
                        "Contrast B+ trees against hash indexes for point queries and ordered range predicates.",
                        "Explain Atomicity, Consistency, Isolation, and Durability (ACID) guarantees via Write-Ahead Logging.",
                        "Trace Two-Phase Locking (2PL) serializability and deadlock prevention.",
                    ],
                    "lessons": [
                        {
                            "lesson_number": 1,
                            "lesson_title": "B+ Tree Disk Pages & ACID Guarantees",
                            "lesson_overview": "Understand high fanout tree height O(log_B N) and concurrent ACID execution.",
                            "topics": [
                                {
                                    "tag": "bplus_tree_acid",
                                    "topic_title": "B+ Tree Architecture & Write-Ahead Logging",
                                    "definition": "A B+ tree is a height-balanced multi-way search tree storing routing keys in internal nodes and all data pointers exclusively in sequentially linked leaf pages.",
                                    "detailed_explanation": (
                                        "Because internal nodes omit full row payloads, a single 4KB-16KB disk page packs hundreds of keys (fanout B ~ 200-500). A table of 100 million rows fits cleanly in a B+ tree of depth 3-4! Doubly-linked leaves let range queries (WHERE score BETWEEN 70 AND 90) scan sequentially without climbing internal levels. Meanwhile, ACID guarantees ensure transactions commit Atomically via Write-Ahead Logging (WAL) before dirty pages flush."
                                    ),
                                    "step_by_step": [
                                        "Traverse root-to-leaf binary search inside each disk page.",
                                        "Follow sibling leaf links cleanly for ordered range predicates.",
                                        "Record UNDO/REDO log entries via WAL before modifying heap/index pages.",
                                    ],
                                    "technical_detail": "B+ Tree Height: h = O(log_B(N))\nTypical B=256 => 256^3 = 16.7M records in just 3 disk page reads",
                                    "worked_example": "Executing SELECT * FROM Orders WHERE amount BETWEEN 500 AND 1200 traverses root -> internal -> leaf for key 500 in 3 I/Os, then walks leaf sibling pointers until key > 1200.",
                                    "practical_application": "InnoDB clustered primary indexes and PostgreSQL B-tree indexes.",
                                }
                            ],
                        }
                    ],
                    "practical_applications": ["High-throughput OLTP banking ledgers", "Low-latency SQL range filtering"],
                    "important_points": [
                        "Hash indexes support O(1) equality lookups (=) ONLY; they cannot accelerate ORDER BY or BETWEEN range queries like B+ trees.",
                        "WAL guarantees Durability and Atomicity even across sudden power crashes.",
                    ],
                    "summary": "B+ trees minimize random disk I/O with high-fanout internal routing and linked leaf pages, while WAL and concurrency locking uphold ACID guarantees.",
                    "short_summary": "High-fanout B+ trees answer point and range SQL queries in ~3-4 disk I/Os while WAL and locking enforce ACID transactions.",
                    "practice_questions": [
                        {
                            "question": "Why are B+ trees preferred over Hash indexes as default SQL table indexes?",
                            "hint": "Compare equality (=) vs range (<, >, BETWEEN, ORDER BY) support.",
                            "answer_outline": "B+ trees accelerate both exact equality lookups and sorted range/prefix queries via linked leaf pages, whereas hash indexes destroy key order.",
                        }
                    ],
                    "references": ["Ramakrishnan & Gehrke — Database Management Systems (Ch. 10 & 16)"],
                    "exam_important_topics": ["B+ Tree Fanout", "Range Scans", "ACID & WAL"],
                    "narration_script": (
                        "In this chapter, we examine how database engines combine fast storage indexing with reliable concurrency control. "
                        "Balanced B+ trees maximize internal page fanout and link leaf pages sequentially, answering range queries on millions of rows in just three or four page reads. Meanwhile, Write-Ahead Logging and strict locking safeguard ACID atomicity and isolation."
                    ),
                    "quiz_questions": [
                        {
                            "question_type": "mcq",
                            "question_text": "Why do B+ trees store full data records or row pointers ONLY at leaf nodes instead of internal routing nodes?",
                            "options": [
                                "To maximize internal page fanout and keep tree height minimal (3-4 levels)",
                                "Because internal nodes cannot store integers",
                                "To eliminate balanced splitting during inserts",
                                "To disable sequential range scans",
                            ],
                            "correct_answer": "To maximize internal page fanout and keep tree height minimal (3-4 levels)",
                            "explanation": "Smaller internal entries pack more child pointers per disk block, slashing tree height.",
                            "concept_tag": "bplus_tree_acid",
                            "bloom_level": "Analyze",
                            "difficulty": "medium",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "fill_blank",
                            "question_text": "The I/O durability rule requiring REDO/UNDO records to reach stable disk before dirty buffer pages flush is called Write-________ Logging.",
                            "correct_answer": "Ahead",
                            "explanation": "Write-Ahead Logging (WAL) ensures crash recovery can safely redo committed writes and undo aborted ones.",
                            "concept_tag": "bplus_tree_acid",
                            "bloom_level": "Remember",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                        {
                            "question_type": "true_false",
                            "question_text": "True or False: A Hash Index accelerates ordered range predicates like BETWEEN 100 AND 500 faster than a B+ Tree.",
                            "options": ["True", "False"],
                            "correct_answer": "False",
                            "explanation": "Hashing scatters adjacent keys randomly across buckets; B+ tree linked leaves support fast ordered scans.",
                            "concept_tag": "bplus_tree_acid",
                            "bloom_level": "Understand",
                            "difficulty": "easy",
                            "marks": 1.0,
                        },
                    ],
                },
            ],
        },
    ]
