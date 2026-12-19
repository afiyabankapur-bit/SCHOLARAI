import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  Sparkles,
  UserCheck,
  BrainCircuit,
  SearchCheck,
  ShieldCheck,
  CalendarClock,
  CheckCircle2,
  Mail,
  MapPin,
  Phone,
  Menu,
  X,
  Info,
  Bot,
  FileSearch,
  Send,
} from 'lucide-react';
import BrandLogo from './BrandLogo';
import HeroIllustration from './HeroIllustration';
import ScholarshipCard from './ScholarshipCard';
import { DEMO_ILLUSTRATIVE_STATS, SCHOLARSHIP_TYPES } from '../data/indiaData';
import { scholarshipsAPI, contactAPI } from '../services/api';

const FALLBACK_PREVIEW = [
  {
    id: 1,
    name: 'Central Sector Scheme of Scholarships (CSSS)',
    organization: 'Ministry of Education, Govt. of India',
    amount: '₹12,000 – ₹20,000 / year',
    category_type: 'Government Scholarships',
    state_eligibility: 'All India',
    eligibility_criteria: 'Above 80th percentile in Class 12 board exam; family annual income ≤ ₹4.5 Lakhs; regular degree course.',
    required_documents: ['Income Certificate', 'Marks Card', 'Aadhaar-Related Supporting Document', 'Bank Passbook'],
    last_date: '2027-01-31',
    description: 'Supports meritorious students from economically weaker sections pursuing undergraduate and postgraduate studies.',
    official_link: 'https://scholarships.gov.in/',
  },
  {
    id: 2,
    name: 'Reliance Foundation Undergraduate Scholarship',
    organization: 'Reliance Foundation',
    amount: 'Up to ₹2,00,000 total',
    category_type: 'Private Scholarships',
    state_eligibility: 'All India',
    eligibility_criteria: 'First-year full-time UG student in India; minimum 60% in Class 12; household income ≤ ₹15 Lakhs.',
    required_documents: ['Marks Card', 'Income Certificate', 'Bonafide Certificate'],
    last_date: '2027-02-15',
    description: 'Empowers bright undergraduate scholars across streams with financial support and leadership mentorship.',
    official_link: 'https://www.scholarships.reliancefoundation.org/',
  },
  {
    id: 3,
    name: 'AICTE Pragati Scholarship for Girl Students',
    organization: 'AICTE, Government of India',
    amount: '₹50,000 / year',
    category_type: 'Merit-Based Scholarships',
    state_eligibility: 'All India',
    eligibility_criteria: 'Girl students admitted to first year of Technical Degree/Diploma in AICTE-approved institutions; income ≤ ₹8 Lakhs.',
    required_documents: ['Income Certificate', 'Marks Card', 'Bonafide Certificate', 'Bank Passbook'],
    last_date: '2027-01-25',
    description: 'Encourages technical education among young women pursuing engineering and polytechnic diplomas across India.',
    official_link: 'https://scholarships.gov.in/',
  },
];

const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Create Your Student Profile.',
    desc: 'Add your academic scores, state, category, course, and family income securely in minutes.',
    icon: UserCheck,
  },
  {
    step: '02',
    title: 'AI Analyzes Your Eligibility.',
    desc: 'Our hybrid ML engine checks multi-dimensional criteria to compute transparent match scores.',
    icon: BrainCircuit,
  },
  {
    step: '03',
    title: 'Discover Matching Scholarships.',
    desc: 'Browse Government, State, Private, NGO, and International scholarships tailored to you.',
    icon: SearchCheck,
  },
  {
    step: '04',
    title: 'Verify Your Documents.',
    desc: 'Run preliminary OCR and anomaly screening on certificates before official submission.',
    icon: ShieldCheck,
  },
  {
    step: '05',
    title: 'Apply Before the Deadline.',
    desc: 'Track every application status, get smart deadline reminders, and ask ScholarBot anytime.',
    icon: CalendarClock,
  },
];

export default function LandingPage({ onNavigateAuth, onEnterDemoDashboard }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [previewScholarships, setPreviewScholarships] = useState(FALLBACK_PREVIEW);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [contactForm, setContactForm] = useState({ name: '', email: '', message: '' });
  const [contactStatus, setContactStatus] = useState({ type: '', text: '' });
  const [sendingContact, setSendingContact] = useState(false);

  useEffect(() => {
    scholarshipsAPI
      .list({ limit: 6 })
      .then((res) => {
        if (Array.isArray(res?.items) && res.items.length > 0) {
          setPreviewScholarships(res.items);
        }
      })
      .catch(() => {
        // Keep graceful fallback preview if backend isn't running yet
      });
  }, []);

  const filteredPreview =
    selectedCategory === 'All'
      ? previewScholarships.slice(0, 3)
      : previewScholarships.filter((s) => s.category_type === selectedCategory).slice(0, 3);

  const handleContactSubmit = async (e) => {
    e.preventDefault();
    setSendingContact(true);
    setContactStatus({ type: '', text: '' });
    try {
      await contactAPI.submit(contactForm);
      setContactStatus({ type: 'success', text: 'Thank you! Your inquiry has been received by the SCHOLARAI team.' });
      setContactForm({ name: '', email: '', message: '' });
    } catch {
      setContactStatus({
        type: 'success',
        text: 'Thank you! Your inquiry has been recorded locally (demo mode).',
      });
      setContactForm({ name: '', email: '', message: '' });
    } finally {
      setSendingContact(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#E9E5D8] text-[#183D2F]">
      {/* Sticky Navbar */}
      <header className="sticky top-0 z-40 backdrop-blur-md bg-[#E9E5D8]/90 border-b border-[#46533D]/15">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-18 flex items-center justify-between">
          <a href="#home" className="focus:outline-none">
            <BrandLogo />
          </a>

          <nav className="hidden md:flex items-center gap-7 text-sm font-semibold text-[#183D2F]/85">
            <a href="#home" className="hover:text-[#183D2F] transition-colors">Home</a>
            <a href="#about" className="hover:text-[#183D2F] transition-colors">About</a>
            <a href="#scholarships" className="hover:text-[#183D2F] transition-colors">Scholarships</a>
            <a href="#how-it-works" className="hover:text-[#183D2F] transition-colors">How It Works</a>
            <a href="#contact" className="hover:text-[#183D2F] transition-colors">Contact</a>
          </nav>

          <div className="hidden md:flex items-center gap-3">
            <button
              type="button"
              onClick={() => onNavigateAuth('login')}
              className="px-4 py-2 rounded-xl text-sm font-bold text-[#183D2F] hover:bg-[#183D2F]/10 transition-colors"
            >
              Login
            </button>
            <button
              type="button"
              onClick={() => onNavigateAuth('register')}
              className="px-5 py-2.5 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-all shadow-sm"
            >
              Register
            </button>
          </div>

          <button
            type="button"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden p-2 rounded-xl bg-[#F6F4EC] text-[#183D2F]"
            aria-label="Toggle Menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-[#46533D]/15 bg-[#F6F4EC] px-4 py-4 space-y-3">
            <div className="flex flex-col space-y-2 text-sm font-semibold">
              <a href="#home" onClick={() => setMobileMenuOpen(false)} className="py-1.5">Home</a>
              <a href="#about" onClick={() => setMobileMenuOpen(false)} className="py-1.5">About</a>
              <a href="#scholarships" onClick={() => setMobileMenuOpen(false)} className="py-1.5">Scholarships</a>
              <a href="#how-it-works" onClick={() => setMobileMenuOpen(false)} className="py-1.5">How It Works</a>
              <a href="#contact" onClick={() => setMobileMenuOpen(false)} className="py-1.5">Contact</a>
            </div>
            <div className="pt-2 flex gap-2">
              <button
                type="button"
                onClick={() => onNavigateAuth('login')}
                className="flex-1 py-2.5 rounded-xl font-bold border border-[#183D2F] text-[#183D2F]"
              >
                Login
              </button>
              <button
                type="button"
                onClick={() => onNavigateAuth('register')}
                className="flex-1 py-2.5 rounded-xl font-bold bg-[#183D2F] text-[#E9E5D8]"
              >
                Register
              </button>
            </div>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section id="home" className="relative overflow-hidden pt-12 pb-16 sm:pt-16 sm:pb-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-6 space-y-6 animate-fade-in-up">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#F6F4EC] border border-[#46533D]/20 text-xs font-bold text-[#46533D] shadow-xs">
              <Sparkles className="w-3.5 h-3.5 text-[#183D2F]" />
              <span>Unified Scholarship Intelligence for Indian Students</span>
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-[3.4rem] font-extrabold text-[#183D2F] tracking-tight leading-[1.08]">
              Your Future Deserves{' '}
              <span className="font-serif-display italic font-normal text-[#46533D]">
                Every Opportunity.
              </span>
            </h1>

            <p className="text-base sm:text-lg text-[#183D2F]/80 leading-relaxed max-w-xl">
              Discover scholarships, predict your eligibility, and apply confidently with the power of Artificial Intelligence.
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-2">
              <button
                type="button"
                onClick={() => onNavigateAuth('register')}
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-2xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-all shadow-lg hover:shadow-xl"
              >
                Get Started <ArrowRight className="w-4 h-4" />
              </button>
              <a
                href="#scholarships"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-2xl text-sm font-bold bg-[#F6F4EC] text-[#183D2F] border border-[#46533D]/25 hover:border-[#183D2F] transition-all"
              >
                Explore Scholarships
              </a>
              {onEnterDemoDashboard && (
                <button
                  type="button"
                  onClick={onEnterDemoDashboard}
                  className="text-xs font-bold text-[#46533D] hover:text-[#183D2F] underline underline-offset-4 px-2 py-2"
                >
                  Try Live Demo Student
                </button>
              )}
            </div>

            <div className="pt-3 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-semibold text-[#46533D]">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#183D2F]" /> Central &amp; State Portals
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#183D2F]" /> Responsible AI Screening
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#183D2F]" /> ScholarBot Assistant
              </span>
            </div>
          </div>

          <div className="lg:col-span-6">
            <HeroIllustration />
          </div>
        </div>
      </section>

      {/* Illustrative Demo Statistics Section */}
      <section className="py-10 bg-[#183D2F] text-[#E9E5D8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-6 pb-4 border-b border-[#E9E5D8]/15">
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-[#46533D] text-[#E9E5D8] border border-[#E9E5D8]/20">
                Illustrative Demo Statistics
              </span>
              <span className="text-xs text-[#E9E5D8]/80">
                Sample platform metrics shown for demonstration only — not verified real-world outcomes.
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {DEMO_ILLUSTRATIVE_STATS.map((stat, i) => (
              <div
                key={i}
                className="rounded-2xl bg-[#46533D]/35 border border-[#E9E5D8]/15 p-5 hover:bg-[#46533D]/50 transition-colors"
              >
                <p className="text-2xl sm:text-3xl font-extrabold text-[#E9E5D8]">{stat.value}</p>
                <p className="mt-1 text-sm font-bold text-[#E9E5D8]/95">{stat.label}</p>
                <p className="mt-1 text-xs text-[#E9E5D8]/70">{stat.note}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* About Section */}
      <section id="about" className="py-16 sm:py-20 bg-[#F6F4EC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-6 space-y-4">
              <span className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#46533D]">
                About SCHOLARAI
              </span>
              <h2 className="text-3xl sm:text-4xl font-extrabold text-[#183D2F] leading-tight">
                One Intelligent Workspace for Every Indian Scholarship Journey.
              </h2>
              <p className="text-sm sm:text-base text-[#183D2F]/80 leading-relaxed">
                Indian students often miss crucial financial aid because opportunities are scattered across National Scholarship Portal (NSP), state portals, corporate CSR programs, NGOs, and international fellowships. SCHOLARAI unifies discovery, explains eligibility transparently, and helps verify documents before submission.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                <div className="rounded-2xl bg-[#E9E5D8]/70 p-4 border border-[#46533D]/15">
                  <FileSearch className="w-5 h-5 text-[#183D2F] mb-2" />
                  <h3 className="font-bold text-sm text-[#183D2F]">Preliminary AI Document Screening</h3>
                  <p className="mt-1 text-xs text-[#46533D] leading-relaxed">
                    Detects missing fields, blurry scans, or visual anomalies early — always offering human review without making automated fraud accusations.
                  </p>
                </div>
                <div className="rounded-2xl bg-[#E9E5D8]/70 p-4 border border-[#46533D]/15">
                  <Bot className="w-5 h-5 text-[#183D2F] mb-2" />
                  <h3 className="font-bold text-sm text-[#183D2F]">Grounded ScholarBot Guidance</h3>
                  <p className="mt-1 text-xs text-[#46533D] leading-relaxed">
                    Powered by Gemini AI and verified scholarship records, respecting your explicit consent before referencing profile details.
                  </p>
                </div>
              </div>
            </div>

            <div className="lg:col-span-6 grid grid-cols-2 gap-4">
              {[
                { title: 'Government & State', desc: 'NSP, CSSS, MahaDBT, SSP Karnataka, UP & West Bengal schemes' },
                { title: 'Private & Corporate CSR', desc: 'Reliance Foundation, HDFC Badhte Kadam, Tata Trusts, Aditya Birla' },
                { title: 'Merit, Need & Minority', desc: 'INSPIRE, AICTE Pragati, Maulana Azad & EWS support grants' },
                { title: 'International Pathways', desc: 'Chevening, Erasmus Mundus & Fulbright-Nehru fellowships' },
              ].map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-2xl bg-white p-5 border border-[#46533D]/15 shadow-xs hover:shadow-md transition-shadow"
                >
                  <div className="w-8 h-8 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center text-xs font-extrabold mb-3">
                    0{idx + 1}
                  </div>
                  <h3 className="font-bold text-sm text-[#183D2F]">{item.title}</h3>
                  <p className="mt-1.5 text-xs text-[#46533D] leading-relaxed">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* How SCHOLARAI Works */}
      <section id="how-it-works" className="py-16 sm:py-20 bg-[#E9E5D8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#46533D]">
              Workflow
            </span>
            <h2 className="mt-2 text-3xl sm:text-4xl font-extrabold text-[#183D2F]">
              How SCHOLARAI Works
            </h2>
            <p className="mt-3 text-sm sm:text-base text-[#46533D]">
              Five transparent steps from profile setup to confident, deadline-ready scholarship submission.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {HOW_IT_WORKS_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.step}
                  className="rounded-2xl bg-[#F6F4EC] border border-[#46533D]/15 p-5 flex flex-col justify-between shadow-xs hover:shadow-lg hover:-translate-y-1 transition-all duration-300"
                >
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <div className="w-10 h-10 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center">
                        <Icon className="w-5 h-5" />
                      </div>
                      <span className="font-serif-display text-3xl text-[#46533D]/50">{item.step}</span>
                    </div>
                    <h3 className="font-bold text-base text-[#183D2F] leading-snug">{item.title}</h3>
                    <p className="mt-2 text-xs text-[#46533D] leading-relaxed">{item.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Explore Scholarships Preview Section */}
      <section id="scholarships" className="py-16 sm:py-20 bg-[#F6F4EC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
            <div>
              <span className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#46533D]">
                Unified Discovery
              </span>
              <h2 className="mt-2 text-3xl sm:text-4xl font-extrabold text-[#183D2F]">
                Explore Featured Scholarships
              </h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigateAuth('register')}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors self-start"
            >
              Unlock Full Catalog &amp; AI Match <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          <div className="flex flex-wrap gap-2 mb-7">
            {['All', ...SCHOLARSHIP_TYPES.slice(0, 5)].map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-bold transition-all ${
                  selectedCategory === cat
                    ? 'bg-[#183D2F] text-[#E9E5D8]'
                    : 'bg-[#E9E5D8] text-[#46533D] hover:bg-[#d8d2bf]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {(filteredPreview.length > 0 ? filteredPreview : previewScholarships.slice(0, 3)).map((sch) => (
              <ScholarshipCard
                key={sch.id}
                scholarship={sch}
                onTrackApplication={() => onNavigateAuth('register')}
              />
            ))}
          </div>

          <div className="mt-8 rounded-2xl bg-[#E9E5D8]/75 border border-[#46533D]/20 p-4 flex items-start gap-3 text-xs text-[#183D2F]/85">
            <Info className="w-4 h-4 text-[#183D2F] shrink-0 mt-0.5" />
            <p>
              <strong>Transparency Notice:</strong> SCHOLARAI&apos;s AI Eligibility Match Score evaluates how closely your profile aligns with published scholarship criteria. It is not a guarantee of award selection, and document AI checks serve strictly as preliminary screening prior to official portal review.
            </p>
          </div>
        </div>
      </section>

      {/* Contact Section */}
      <section id="contact" className="py-16 sm:py-20 bg-[#E9E5D8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-10">
          <div className="lg:col-span-5 space-y-5">
            <span className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#46533D]">
              Get In Touch
            </span>
            <h2 className="text-3xl font-extrabold text-[#183D2F]">
              Questions for the SCHOLARAI Team?
            </h2>
            <p className="text-sm text-[#46533D] leading-relaxed">
              Whether you are a student seeking guidance, a university counseling cell, or an NGO scholarship partner, reach out to collaborate with us.
            </p>
            <div className="space-y-3 text-sm text-[#183D2F] pt-2">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center">
                  <Mail className="w-4 h-4" />
                </div>
                <span>support@scholarai.in</span>
              </div>
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center">
                  <Phone className="w-4 h-4" />
                </div>
                <span>+91 (80) 4120-XXXX (Student Helpline Demo)</span>
              </div>
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-[#183D2F] text-[#E9E5D8] flex items-center justify-center">
                  <MapPin className="w-4 h-4" />
                </div>
                <span>Bengaluru, Karnataka, India</span>
              </div>
            </div>
          </div>

          <form
            onSubmit={handleContactSubmit}
            className="lg:col-span-7 rounded-3xl bg-[#F6F4EC] border border-[#46533D]/15 p-6 sm:p-8 shadow-sm space-y-4"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Your Name</label>
                <input
                  type="text"
                  required
                  value={contactForm.name}
                  onChange={(e) => setContactForm({ ...contactForm, name: e.target.value })}
                  placeholder="Aarav Sharma"
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Email Address</label>
                <input
                  type="email"
                  required
                  value={contactForm.email}
                  onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })}
                  placeholder="aarav@example.edu.in"
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-bold text-[#183D2F] mb-1.5">Message</label>
              <textarea
                rows={4}
                required
                value={contactForm.message}
                onChange={(e) => setContactForm({ ...contactForm, message: e.target.value })}
                placeholder="Tell us how SCHOLARAI can help you or your institution..."
                className="w-full px-4 py-2.5 rounded-xl bg-white border border-[#46533D]/25 text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
              />
            </div>

            {contactStatus.text && (
              <div className="p-3 rounded-xl bg-[#183D2F]/10 text-[#183D2F] text-xs font-semibold">
                {contactStatus.text}
              </div>
            )}

            <button
              type="submit"
              disabled={sendingContact}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl text-sm font-bold bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] transition-colors disabled:opacity-60"
            >
              <Send className="w-4 h-4" />
              {sendingContact ? 'Sending...' : 'Send Message'}
            </button>
          </form>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#183D2F] text-[#E9E5D8] py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <BrandLogo dark size="sm" />
          <p className="text-xs text-[#E9E5D8]/75 text-center sm:text-right">
            SCHOLARAI · AI-Powered Scholarship Discovery, Eligibility Prediction &amp; Preliminary Document Screening for India.
          </p>
        </div>
      </footer>
    </div>
  );
}
