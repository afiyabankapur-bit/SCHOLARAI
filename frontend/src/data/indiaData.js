export const INDIAN_STATES = [
  'All India',
  'Andhra Pradesh',
  'Arunachal Pradesh',
  'Assam',
  'Bihar',
  'Chhattisgarh',
  'Delhi',
  'Goa',
  'Gujarat',
  'Haryana',
  'Himachal Pradesh',
  'Jammu & Kashmir',
  'Jharkhand',
  'Karnataka',
  'Kerala',
  'Madhya Pradesh',
  'Maharashtra',
  'Manipur',
  'Meghalaya',
  'Mizoram',
  'Nagaland',
  'Odisha',
  'Punjab',
  'Rajasthan',
  'Sikkim',
  'Tamil Nadu',
  'Telangana',
  'Tripura',
  'Uttar Pradesh',
  'Uttarakhand',
  'West Bengal',
];

export const STUDENT_CATEGORIES = [
  'General',
  'OBC',
  'SC',
  'ST',
  'EWS',
  'Minority',
  'PWD',
];

export const EDUCATION_LEVELS = [
  'Class 11-12',
  'Diploma / Polytechnic',
  'Undergraduate (UG)',
  'Postgraduate (PG)',
  'PhD / Research',
  'Study Abroad (PG/Research)',
];

export const COURSES = [
  'All Courses',
  'B.Tech / B.E. (Engineering)',
  'MBBS / Medical & Allied Health',
  'B.Sc / Pure Sciences',
  'B.Com / Finance & Commerce',
  'B.A. / Humanities & Social Sciences',
  'BBA / MBA (Management)',
  'M.Tech / M.Sc / Postgraduate',
  'Law (LLB / Integrated)',
  'Polytechnic / Diploma',
  'Class 11-12 (Science/Commerce/Arts)',
];

export const SCHOLARSHIP_TYPES = [
  'Government Scholarships',
  'State Government Scholarships',
  'Private Scholarships',
  'NGO Scholarships',
  'Merit-Based Scholarships',
  'Need-Based Scholarships',
  'Minority Scholarships',
  'International Scholarships',
];

export const DOCUMENT_TYPES = [
  {
    id: 'income_certificate',
    label: 'Income Certificate',
    hint: 'Issued by Tehsildar / Revenue Authority showing annual family income.',
    requiredFields: ['Certificate Number', 'Applicant / Parent Name', 'Annual Income', 'Issue Date', 'Issuing Authority'],
  },
  {
    id: 'caste_certificate',
    label: 'Caste Certificate',
    hint: 'Official SC/ST/OBC/EWS category certificate issued by competent state authority.',
    requiredFields: ['Certificate Number', 'Student Name', 'Category / Sub-caste', 'Issuing District'],
  },
  {
    id: 'aadhaar_support',
    label: 'Aadhaar-Related Supporting Document',
    hint: 'Masked Aadhaar / VID acknowledgement where genuinely required by scheme guidelines.',
    requiredFields: ['Masked Aadhaar / VID', 'Full Name', 'Date of Birth / YOB'],
  },
  {
    id: 'marks_card',
    label: 'Marks Card / Academic Transcript',
    hint: 'Latest board or university marksheet displaying percentage or CGPA.',
    requiredFields: ['Student Name', 'Roll / Register Number', 'Institution / Board', 'Marks / CGPA'],
  },
  {
    id: 'bonafide_certificate',
    label: 'Bonafide Certificate',
    hint: 'Current academic year enrollment confirmation from your college/university.',
    requiredFields: ['Student Name', 'College / University', 'Course & Year', 'Principal / Registrar Seal'],
  },
  {
    id: 'bank_passbook',
    label: 'Bank Passbook (DBT Seeded)',
    hint: 'First page showing account holder name, account number, and IFSC code.',
    requiredFields: ['Account Holder Name', 'Account Number', 'IFSC Code', 'Bank Branch'],
  },
  {
    id: 'disability_certificate',
    label: 'Disability Certificate (UDID)',
    hint: 'UDID / Medical Board certificate specifying disability percentage (where applicable).',
    requiredFields: ['UDID / Certificate No.', 'Student Name', 'Disability Percentage'],
  },
];

export const APPLICATION_STATUSES = [
  'Not Applied',
  'Application Started',
  'Submitted',
  'Under Review',
  'Approved',
  'Rejected',
];

export const DEMO_ILLUSTRATIVE_STATS = [
  {
    label: 'Unified Scholarship Schemes (Demo Catalog)',
    value: '18+ Curated',
    note: 'Illustrative demo dataset across 8 categories',
  },
  {
    label: 'Eligibility Criteria Evaluated',
    value: '6 Dimensions',
    note: 'Academics, income, state, category, course & institution',
  },
  {
    label: 'Document Forensic Checks',
    value: '5-Stage Pipeline',
    note: 'Preliminary OCR + image anomaly screening',
  },
  {
    label: 'AI Guidance Availability',
    value: '24/7 ScholarBot',
    note: 'Grounded in verified catalog & consented profile',
  },
];
