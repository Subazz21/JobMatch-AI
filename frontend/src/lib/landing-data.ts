export interface FeatureItem {
  id: string;
  title: string;
  description: string;
  tag: string;
  icon: "file-scan" | "target" | "git-branch" | "sparkles" | "messages" | "kanban";
}

export interface ScoringWeight {
  label: string;
  weight: number;
  sampleScore: number;
  evidence: string;
  colorClass: string;
}

export interface PricingPlan {
  code: "free" | "pro_monthly" | "pro_quarterly";
  name: string;
  price: string;
  cadence: string;
  description: string;
  highlighted?: boolean;
  badge?: string;
  ctaLabel: string;
  ctaHref: string;
  features: string[];
}

export interface FaqItem {
  question: string;
  answer: string;
}

export const NAV_LINKS = [
  { label: "Features", href: "#features" },
  { label: "How it works", href: "#how-it-works" },
  { label: "Scoring", href: "#scoring" },
  { label: "Pricing", href: "#pricing" },
  { label: "FAQ", href: "#faq" },
] as const;

export const FEATURES: FeatureItem[] = [
  {
    id: "ats-analysis",
    title: "Heuristic ATS Analysis",
    description:
      "Validate PDF hygiene, section structure, contact completeness, and role keyword coverage with transparent, clearly labeled heuristic scoring.",
    tag: "ResumeParser + ATSAnalyzer",
    icon: "file-scan",
  },
  {
    id: "job-matching",
    title: "Explainable Job Matching",
    description:
      "Hybrid semantic similarity and structured skill overlap tailored for Indian fresher roles across Bengaluru, Hyderabad, Pune, Chennai, NCR, and remote.",
    tag: "JobMatchingEngine",
    icon: "target",
  },
  {
    id: "skill-gaps",
    title: "Skill Gap Roadmap",
    description:
      "See exact required vs preferred missing skills for your target role, prioritized into a realistic week-by-week learning roadmap.",
    tag: "SkillGapAnalyzer",
    icon: "git-branch",
  },
  {
    id: "resume-optimizer",
    title: "Grounded Resume Suggestions",
    description:
      "Sharpen bullet points and action verbs using your actual projects and internships—never fabricating skills, metrics, or work history.",
    tag: "ResumeOptimizer",
    icon: "sparkles",
  },
  {
    id: "interview-prep",
    title: "Role & Resume Interview Prep",
    description:
      "Generate technical, project deep-dive, and HR questions grounded in your resume and the job description, complete with evaluation rubrics.",
    tag: "InterviewGenerator",
    icon: "messages",
  },
  {
    id: "app-tracker",
    title: "Application Tracker",
    description:
      "Organize every application from applied and shortlisted to interview, rejected, or offer—with notes, follow-ups, and saved jobs.",
    tag: "Pipeline Workspace",
    icon: "kanban",
  },
];

export const HOW_IT_WORKS_STEPS = [
  {
    step: "01",
    title: "Upload your PDF resume",
    description:
      "Files are type-checked, size-limited (5 MB), and parsed locally or securely to extract education, skills, projects, and experience.",
  },
  {
    step: "02",
    title: "Review ATS & skill signals",
    description:
      "Get a clearly labeled heuristic ATS score with evidence-backed suggestions on structure, formatting, and missing role keywords.",
  },
  {
    step: "03",
    title: "Explore matched fresher roles",
    description:
      "Compare jobs using weighted semantic and skill scoring—inspect every matched skill, missing requirement, and score component.",
  },
  {
    step: "04",
    title: "Prepare, apply & track",
    description:
      "Follow your skill roadmap, practice tailored interview questions, and track applications across every hiring stage.",
  },
] as const;

export const SCORING_WEIGHTS: ScoringWeight[] = [
  {
    label: "Required & Preferred Skills",
    weight: 35,
    sampleScore: 84,
    evidence: "Matched: Python, SQL, FastAPI, Git (Missing: Docker)",
    colorClass: "bg-brand-blue",
  },
  {
    label: "Semantic Similarity",
    weight: 30,
    sampleScore: 78,
    evidence: "Cosine similarity between resume and JD embeddings",
    colorClass: "bg-brand-violet",
  },
  {
    label: "Experience Compatibility",
    weight: 15,
    sampleScore: 100,
    evidence: "0–1.5 yrs fresher role fits internship + project profile",
    colorClass: "bg-sky-500",
  },
  {
    label: "Education Relevance",
    weight: 10,
    sampleScore: 95,
    evidence: "Degree relevance only — strictly no college-tier bias",
    colorClass: "bg-indigo-400",
  },
  {
    label: "Location & Work Mode",
    weight: 10,
    sampleScore: 100,
    evidence: "Hybrid Bengaluru matches preferred locations",
    colorClass: "bg-violet-400",
  },
];

export const PRICING_PLANS: PricingPlan[] = [
  {
    code: "free",
    name: "Free",
    price: "₹0",
    cadence: "forever",
    description: "Everything a fresher needs to audit a resume and discover matched roles.",
    ctaLabel: "Start Free",
    ctaHref: "/register",
    features: [
      "PDF/DOCX resume parsing & editable profile",
      "3 heuristic ATS checks per month",
      "10 AI career assistant messages per month",
      "Up to 10 personalized job match breakdowns",
      "Application tracker (Kanban & list views)",
      "JSON data export & permanent account deletion",
    ],
  },
  {
    code: "pro_monthly",
    name: "Pro Monthly",
    price: "₹199",
    cadence: "per month",
    description: "Built for active placement season and off-campus job sprints.",
    highlighted: true,
    badge: "Most popular",
    ctaLabel: "Choose Pro Monthly",
    ctaHref: "/register?plan=pro_monthly",
    features: [
      "50 heuristic ATS analyses & roadmaps / month",
      "200 AI career assistant messages / month",
      "40 grounded bullet rewrite sessions / month",
      "25 tailored interview prep & evaluations / month",
      "Enhanced personalized job matching",
      "Razorpay test-mode checkout & invoice references",
    ],
  },
  {
    code: "pro_quarterly",
    name: "Pro Annual",
    price: "₹1,499",
    cadence: "per year",
    description: "Save ~37% across a full campus or career transition year (₹125/mo effective).",
    ctaLabel: "Choose Annual",
    ctaHref: "/register?plan=pro_annual",
    features: [
      "Everything in Pro Monthly",
      "100 ATS analyses & 500 AI chats / month",
      "60 interview prep sessions / month",
      "Razorpay test-mode checkout in dev",
      "Verified server-side webhook billing",
      "Cancel anytime — keep your exported data",
    ],
  },
];

export const FAQS: FaqItem[] = [
  {
    question: "Does JobMatch AI guarantee a job or interview call?",
    answer:
      "No. JobMatch AI is a career decision-support tool. Match scores, heuristic ATS checks, and AI-assisted suggestions help you prioritize applications and strengthen your resume, but hiring decisions depend solely on employers.",
  },
  {
    question: "How is the ATS score calculated?",
    answer:
      "Our ATS score is a clearly labeled heuristic score computed deterministically from PDF readability, section completeness (education, skills, projects, experience, contact info), formatting hygiene, and target-role keyword coverage. It does not claim to replicate any proprietary employer ATS.",
  },
  {
    question: "Are the job listings real?",
    answer:
      "In local development and demo mode, listings are synthetic sample roles tailored to Indian freshers and are explicitly labeled with a Demo Data badge. Production deployments connect to legitimate job data APIs through our JobProvider abstraction layer.",
  },
  {
    question: "Do you use college tier, gender, age, or caste in ranking?",
    answer:
      "No. Match scoring strictly excludes protected attributes and personal identifiers (name, gender, age, caste, religion, photo, marital status, and college-tier bias). Scores are computed purely from verified skills, relevant degree field, projects/experience, target role, and stated location preference.",
  },
  {
    question: "How is my resume protected, and can I delete my data?",
    answer:
      "Uploads are restricted to PDF files up to 5 MB, validated by MIME type and file signature, and stored privately under randomized keys. Explicit AI-processing consent is recorded during onboarding. You can export your data as JSON or permanently delete your account and resumes at any time.",
  },
  {
    question: "Are payments live right now?",
    answer:
      "During development, Razorpay is integrated in test mode only with server-side order creation and HMAC-SHA256 webhook signature verification. No real money is charged in demo/test environments.",
  },
];

export const FAIRNESS_GUARDS = [
  "No gender, age, caste, religion, or photo features",
  "No college-tier penalty in scoring formula",
  "No fabricated candidate skills or experience",
  "Every match score exposes exact weights & evidence",
  "Consent-gated resume parsing & DPDP-aligned deletion",
] as const;
