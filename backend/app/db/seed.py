import os
import uuid
from datetime import datetime, timezone, timedelta
from app.core.database import SessionLocal, Base, engine
from app.core.security import get_password_hash
from app.models.entities import (
    Institution, Department, User, Course, Section, GeneratedArtifact,
    Quiz, QuizQuestion, Enrollment, StudentProgress, QuizAttempt, QuizAnswer,
    Notification, Certificate, IntegrationSetting
)
from app.services.pdf_generator import generate_notes_pdf
from app.services.docx_generator import generate_notes_docx
from app.services.video_generator import generate_lesson_video
from app.services.certificate_generator import generate_certificate_pdf

def seed_database():
    print("=== Starting EduAI Database Seeding ===")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        existing_inst = db.query(Institution).filter(Institution.code == "DEMO-UNIV").first()
        if existing_inst:
            print("Database already contains seed institution. Skipping.")
            return

        # 1. Institution
        inst = Institution(
            name="EduAI University of Technology",
            code="DEMO-UNIV",
            domain="eduai.edu",
            primary_color="#245B49",
            settings_json={"branding": "Modern Editorial Academic"}
        )
        db.add(inst)
        db.commit()
        db.refresh(inst)

        # 2. Departments
        dept_cs = Department(institution_id=inst.id, name="School of Computing & Data Science", code="CS")
        dept_ee = Department(institution_id=inst.id, name="Department of Electrical Engineering", code="EE")
        dept_math = Department(institution_id=inst.id, name="Department of Mathematics & Statistics", code="MATH")
        db.add_all([dept_cs, dept_ee, dept_math])
        db.commit()

        # 3. Users
        # Admin
        admin = User(
            institution_id=inst.id,
            email="admin@eduai.edu",
            hashed_password=get_password_hash("admin123"),
            full_name="Dr. Eleanor Vance (Dean)",
            role="admin",
            is_active=True,
            is_verified=True
        )
        # HOD
        hod = User(
            institution_id=inst.id,
            department_id=dept_cs.id,
            email="hod.cs@eduai.edu",
            hashed_password=get_password_hash("hod123"),
            full_name="Prof. Marcus Sterling (HOD)",
            role="hod",
            is_active=True,
            is_verified=True
        )
        db.add_all([admin, hod])
        db.commit()

        dept_cs.hod_id = hod.id
        db.commit()

        # Teachers
        teacher_alan = User(
            institution_id=inst.id,
            department_id=dept_cs.id,
            email="teacher.alan@eduai.edu",
            hashed_password=get_password_hash("teacher123"),
            full_name="Prof. Alan Turing",
            role="teacher",
            is_active=True,
            is_verified=True
        )
        teacher_ada = User(
            institution_id=inst.id,
            department_id=dept_cs.id,
            email="teacher.ada@eduai.edu",
            hashed_password=get_password_hash("teacher123"),
            full_name="Dr. Ada Lovelace",
            role="teacher",
            is_active=True,
            is_verified=True
        )
        db.add_all([teacher_alan, teacher_ada])
        db.commit()

        # 10 Students
        students = []
        for i in range(1, 11):
            s = User(
                institution_id=inst.id,
                department_id=dept_cs.id,
                email=f"student{i}@eduai.edu",
                hashed_password=get_password_hash("student123"),
                full_name=f"Student Scholar #{i}",
                role="student",
                is_active=True,
                is_verified=True
            )
            students.append(s)
            db.add(s)
        db.commit()

        # 4. Courses
        courses_data = [
            {
                "title": "Introduction to Machine Learning",
                "desc": "A foundational university course covering supervised learning, classification, neural networks, and empirical model evaluation.",
                "domain": "Computer Science & Artificial Intelligence",
                "level": "Undergraduate",
                "teacher": teacher_alan,
                "sections": [
                    {
                        "title": "Supervised Learning & Statistical Formulations",
                        "bloom": "Understand",
                        "importance": 9,
                        "script": {
                            "title": "Supervised Learning & Statistical Formulations",
                            "bloom_level": "Understand",
                            "exam_importance": 9,
                            "learning_objectives": [
                                "Formulate linear models and loss functions rigorously",
                                "Derive analytical gradients and gradient descent update equations",
                                "Analyze convergence criteria under convex loss surfaces"
                            ],
                            "concepts": [
                                {
                                    "tag": "LinearRegression",
                                    "title": "Linear Regression & Mean Squared Error",
                                    "definition": "A parametric approach modeling relationship between dependent scalar and explanatory variables.",
                                    "explanation": "We seek parameter vector theta minimizing expected quadratic deviation.",
                                    "formula": "\\mathcal{L}(\\theta) = \\frac{1}{2m} \\sum_{i=1}^m (h_\\theta(x^{(i)}) - y^{(i)})^2",
                                    "code_example": "theta = theta - alpha * (1/m) * (X.T @ (X @ theta - y))",
                                    "practical_example": "Predicting real estate valuation and sensor telemetry drift."
                                }
                            ],
                            "narration_script": "Welcome to Section 1 of Introduction to Machine Learning. Today we lay the statistical foundations of supervised learning, walking from loss function optimization through gradient descent.",
                            "summary": "Supervised learning models input-output mapping through loss minimization."
                        }
                    },
                    {
                        "title": "Logistic Regression, Cross-Entropy & Classification",
                        "bloom": "Apply",
                        "importance": 9,
                        "script": {
                            "title": "Logistic Regression, Cross-Entropy & Classification",
                            "bloom_level": "Apply",
                            "exam_importance": 9,
                            "learning_objectives": [
                                "Map continuous predictions to probabilities using the sigmoid function",
                                "Formulate binary cross-entropy loss",
                                "Evaluate precision, recall, and ROC curves"
                            ],
                            "concepts": [
                                {
                                    "tag": "LogisticRegression",
                                    "title": "The Sigmoid Activation & Decision Boundary",
                                    "definition": "The logistic function maps real numbers to probabilities in range (0, 1).",
                                    "explanation": "Decision boundaries separate positive and negative classes via thresholding.",
                                    "formula": "\\sigma(z) = \\frac{1}{1 + e^{-z}}",
                                    "code_example": "probs = 1 / (1 + np.exp(-z))",
                                    "practical_example": "Medical diagnosis classification and fraud detection systems."
                                }
                            ],
                            "narration_script": "In this second section, we transition to classification problems using logistic regression and cross-entropy loss.",
                            "summary": "Logistic regression produces probabilistic outputs for discrete classification."
                        }
                    },
                    {
                        "title": "Regularization, Bias-Variance Tradeoff & Evaluation",
                        "bloom": "Analyze",
                        "importance": 10,
                        "script": {
                            "title": "Regularization, Bias-Variance Tradeoff & Evaluation",
                            "bloom_level": "Analyze",
                            "exam_importance": 10,
                            "learning_objectives": [
                                "Diagnose high bias vs high variance",
                                "Apply L1 (Lasso) and L2 (Ridge) penalties",
                                "Implement k-fold cross validation"
                            ],
                            "concepts": [
                                {
                                    "tag": "Regularization",
                                    "title": "L2 Ridge Regularization",
                                    "definition": "Constraining the L2 norm of weight vectors to prevent overfitting.",
                                    "explanation": "Penalizes excessive parameter magnitude without forcing sparsity.",
                                    "formula": "\\mathcal{L}_{\\text{reg}} = \\mathcal{L}(\\theta) + \\lambda ||\\theta||_2^2",
                                    "code_example": "loss = mse_loss + lambda_reg * np.sum(theta ** 2)",
                                    "practical_example": "Stabilizing deep neural networks with millions of parameters."
                                }
                            ],
                            "narration_script": "Section 3 addresses the crucial challenge of model generalization, analyzing the bias-variance tradeoff and regularization.",
                            "summary": "Regularization balances complexity and variance to ensure test-time robustness."
                        }
                    }
                ]
            },
            {
                "title": "Distributed Systems & Cloud Architecture",
                "desc": "Advanced study of consensus protocols (Raft/Paxos), fault tolerance, CAP theorem, and distributed storage engines.",
                "domain": "Systems & Cloud Computing",
                "level": "Postgraduate",
                "teacher": teacher_ada,
                "sections": [
                    {
                        "title": "Consensus Protocols & State Machine Replication",
                        "bloom": "Analyze",
                        "importance": 10,
                        "script": {
                            "title": "Consensus Protocols & State Machine Replication",
                            "bloom_level": "Analyze",
                            "exam_importance": 10,
                            "learning_objectives": ["Understand Raft leader election", "Ensure linearizable distributed logs"],
                            "concepts": [{"tag": "RaftConsensus", "title": "Raft Leader Election", "definition": "Quorum-based consensus", "explanation": "Ensures consistency across node failures.", "formula": "\\text{Quorum} = \\lfloor N/2 \\rfloor + 1"}],
                            "narration_script": "Welcome to Distributed Systems. Today we analyze leader election and log replication under network partition conditions.",
                            "summary": "Quorum consensus ensures linearizability."
                        }
                    }
                ]
            },
            {
                "title": "Applied Algorithms & Computational Complexity",
                "desc": "Rigorous algorithmic problem solving, dynamic programming, network flow algorithms, and NP-completeness proofs.",
                "domain": "Theoretical Computer Science",
                "level": "Undergraduate",
                "teacher": teacher_alan,
                "sections": [
                    {
                        "title": "Dynamic Programming & Optimal Substructure",
                        "bloom": "Evaluate",
                        "importance": 9,
                        "script": {
                            "title": "Dynamic Programming & Optimal Substructure",
                            "bloom_level": "Evaluate",
                            "exam_importance": 9,
                            "learning_objectives": ["Identify overlapping subproblems", "Formulate recurrence relations"],
                            "concepts": [{"tag": "DynamicProgramming", "title": "Memoization vs Tabulation", "definition": "State space caching", "explanation": "Reduces exponential recursive trees to polynomial time.", "formula": "T(n) = O(n \\cdot W)"}],
                            "narration_script": "In this algorithmic masterclass, we explore dynamic programming paradigms.",
                            "summary": "DP converts recursive exponential algorithms to polynomial runtimes."
                        }
                    }
                ]
            }
        ]

        for c_data in courses_data:
            course = Course(
                institution_id=inst.id,
                department_id=dept_cs.id,
                teacher_id=c_data["teacher"].id,
                title=c_data["title"],
                description=c_data["desc"],
                subject_domain=c_data["domain"],
                academic_level=c_data["level"],
                teaching_style="Rigorous Academic & Mathematical",
                is_published=True,
                approval_status="approved",
                approval_comment="Approved by Department Head for academic term."
            )
            db.add(course)
            db.commit()
            db.refresh(course)

            # Generate sections & artifacts
            for s_idx, sec_info in enumerate(c_data["sections"]):
                sec_num = s_idx + 1
                section = Section(
                    course_id=course.id,
                    section_number=sec_num,
                    title=sec_info["title"],
                    duration_minutes=15,
                    bloom_level=sec_info["bloom"],
                    exam_importance=sec_info["importance"],
                    is_unlocked_by_default=(sec_num == 1)
                )
                db.add(section)
                db.commit()
                db.refresh(section)

                s_script = sec_info["script"]

                # 1. Script Artifact
                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="script",
                    content_json=s_script,
                    status="completed"
                ))

                # 2. PDF & DOCX Notes
                pdf_fname = f"notes_{course.id[:8]}_sec_{sec_num}.pdf"
                docx_fname = f"notes_{course.id[:8]}_sec_{sec_num}.docx"
                try:
                    generate_notes_pdf(course.title, section.title, s_script, pdf_fname)
                    generate_notes_docx(course.title, section.title, s_script, docx_fname)
                except Exception as e:
                    print(f"Error generating notes: {e}")

                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="notes_pdf",
                    file_url=f"/api/v1/courses/notes/{pdf_fname}",
                    status="completed"
                ))
                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="notes_docx",
                    file_url=f"/api/v1/courses/notes/{docx_fname}",
                    status="completed"
                ))

                # 3. Main & Summary Videos
                main_vid_fname = f"video_{course.id[:8]}_sec_{sec_num}_main.mp4"
                sum_vid_fname = f"video_{course.id[:8]}_sec_{sec_num}_summary.mp4"
                key_pts = [c["title"] for c in s_script.get("concepts", [])]

                try:
                    generate_lesson_video(course.title, section.title, s_script["narration_script"], key_pts, main_vid_fname, is_summary=False)
                    generate_lesson_video(course.title, f"Summary: {section.title}", s_script["summary"], key_pts[:2], sum_vid_fname, is_summary=True)
                except Exception as e:
                    print(f"Error generating video: {e}")

                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="main_video",
                    file_url=f"/api/v1/courses/media/{main_vid_fname}",
                    status="completed"
                ))
                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="summary_video",
                    file_url=f"/api/v1/courses/media/{sum_vid_fname}",
                    status="completed"
                ))

                # 4. Quiz with all 4 question types
                quiz = Quiz(
                    section_id=section.id,
                    title=f"{section.title} Mastery Assessment",
                    pass_percentage=70,
                    time_limit_minutes=15
                )
                db.add(quiz)
                db.commit()
                db.refresh(quiz)

                q1 = QuizQuestion(
                    quiz_id=quiz.id,
                    question_type="mcq",
                    question_text=f"What is the mathematical consequence of minimizing Mean Squared Error under Gaussian noise assumptions?",
                    options_json=[
                        "It corresponds to the Maximum Likelihood Estimate of parameters",
                        "It strictly forces 50% of the weights to zero",
                        "It creates non-convex local minima",
                        "It violates the Gauss-Markov theorem"
                    ],
                    correct_answer="It corresponds to the Maximum Likelihood Estimate of parameters",
                    explanation="Under zero-mean Gaussian noise, minimizing MSE is mathematically equivalent to maximizing log-likelihood.",
                    concept_tag="LinearRegression",
                    bloom_level="Understand",
                    exam_importance=9,
                    video_timestamp_sec=45
                )
                q2 = QuizQuestion(
                    quiz_id=quiz.id,
                    question_type="true_false",
                    question_text="The sigmoid function's derivative achieves its maximum value at z = 0.",
                    options_json=["True", "False"],
                    correct_answer="True",
                    explanation="At z = 0, sigma(0) = 0.5, so sigma'(0) = 0.5 * (1 - 0.5) = 0.25, the global maximum.",
                    concept_tag="LogisticRegression",
                    bloom_level="Apply",
                    exam_importance=8,
                    video_timestamp_sec=90
                )
                q3 = QuizQuestion(
                    quiz_id=quiz.id,
                    question_type="fill_blank",
                    question_text="L2 regularization is also commonly designated in literature as _______ regression.",
                    options_json=None,
                    correct_answer="ridge",
                    explanation="L2 penalty corresponds to Ridge regression, whereas L1 corresponds to Lasso.",
                    concept_tag="Regularization",
                    bloom_level="Remember",
                    exam_importance=8,
                    video_timestamp_sec=140
                )
                q4 = QuizQuestion(
                    quiz_id=quiz.id,
                    question_type="short_answer",
                    question_text="Explain why L1 regularization produces sparse feature weights while L2 regularization does not.",
                    options_json=None,
                    correct_answer=None,
                    model_answer="The L1 penalty constraint has sharp corners on coordinate axes (a diamond in 2D), meaning the elliptical contours of the objective function are geometrically likely to intersect at an axis where one or more weights are exactly zero. In contrast, the L2 constraint is a smooth circle/sphere, leading to intersections where weights shrink but rarely reach absolute zero.",
                    explanation="A full answer must contrast the geometry of the diamond (L1) vs circle (L2) constraint boundaries.",
                    concept_tag="Regularization",
                    bloom_level="Analyze",
                    exam_importance=10,
                    video_timestamp_sec=210
                )
                db.add_all([q1, q2, q3, q4])

                db.add(GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="quiz",
                    content_json={"question_count": 4},
                    status="completed"
                ))

            db.commit()

        # 5. Enroll Students and populate realistic progress
        first_course = db.query(Course).first()
        sec1 = first_course.sections[0]
        sec2 = first_course.sections[1]

        for idx, student in enumerate(students):
            enr = Enrollment(
                institution_id=inst.id,
                student_id=student.id,
                course_id=first_course.id,
                is_completed=(idx < 2)
            )
            db.add(enr)
            db.commit()

            # Section 1 progress (watched 100%, passed quiz)
            p1 = StudentProgress(
                student_id=student.id,
                section_id=sec1.id,
                video_watched_seconds=600.0,
                video_duration_seconds=600.0,
                video_watch_percentage=100.0,
                is_video_completed=True,
                is_quiz_passed=True,
                is_unlocked=True
            )
            # Section 2 progress (unlocked because passed sec 1)
            p2 = StudentProgress(
                student_id=student.id,
                section_id=sec2.id,
                video_watched_seconds=350.0 if idx > 4 else 600.0,
                video_duration_seconds=600.0,
                video_watch_percentage=58.3 if idx > 4 else 100.0,
                is_video_completed=(idx <= 4),
                is_quiz_passed=(idx <= 3),
                is_unlocked=True
            )
            db.add_all([p1, p2])

            # Quiz Attempts
            q_attempt = QuizAttempt(
                student_id=student.id,
                quiz_id=sec1.quiz.id,
                score=85.0 if idx % 2 == 0 else 65.0,
                total_points=100.0,
                passed=(idx % 2 == 0 or idx < 5)
            )
            db.add(q_attempt)

            # Seed notification
            notif = Notification(
                user_id=student.id,
                title="Welcome to EduAI Platform",
                message=f"Welcome to {inst.name}. Your enrolled courses are now ready.",
                type="info",
                link_url="/courses"
            )
            db.add(notif)

        # 6. Seed a sample certificate for student 1
        cert_code = "EDU-DEMO-2026"
        cert = Certificate(
            certificate_code=cert_code,
            student_id=students[0].id,
            course_id=first_course.id,
            institution_id=inst.id,
            verification_hash=uuid.uuid4().hex
        )
        db.add(cert)
        db.commit()

        generate_certificate_pdf(
            student_name=students[0].full_name,
            course_title=first_course.title,
            institution_name=inst.name,
            certificate_code=cert_code,
            issued_at=datetime.now(timezone.utc)
        )
        cert.pdf_url = f"/api/v1/certificates/download/{cert_code}"
        db.commit()

        print("=== EduAI Database Seed Completed Successfully! ===")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
