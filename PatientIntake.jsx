import React, { useState } from 'react';

const COMMON_SYMPTOMS = [
  'Fever',
  'Cough',
  'Headache',
  'Fatigue',
  'Sore throat',
  'Shortness of breath',
  'Nausea',
  'Body ache',
];

const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'Hindi (हिंदी)' },
  { code: 'mr', label: 'Marathi (मराठी)' },
  { code: 'es', label: 'Spanish' },
];

export default function PatientIntake() {
  const [age, setAge] = useState(25);
  const [language, setLanguage] = useState('');
  const [selectedSymptoms, setSelectedSymptoms] = useState([]);
  const [description, setDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const toggleSymptom = (symptom) => {
    setSelectedSymptoms((prev) =>
      prev.includes(symptom)
        ? prev.filter((item) => item !== symptom)
        : [...prev, symptom]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    const payload = {
      age,
      language,
      symptoms: selectedSymptoms,
      description,
    };

    try {
      // Connect to FastAPI backend endpoint
      const response = await fetch('http://localhost:8000/api/screen', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      console.log('Screening result:', data);
    } catch (err) {
      console.error('Submission error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F6F0] flex items-center justify-center p-4">
      <div className="w-full max-w-xl bg-white rounded-3xl shadow-sm border border-stone-200/70 p-8 md:p-10">
        
        {/* Header */}
        <div className="text-center mb-6">
          <span className="text-[11px] tracking-widest font-bold text-stone-400 uppercase">
            Patient Intake
          </span>
          <h1 className="text-2xl md:text-3xl font-serif font-semibold text-stone-800 mt-1">
            Let's start your screening
          </h1>
          <p className="text-xs md:text-sm text-stone-500 mt-1.5">
            A few quick details so we can route you to the right questions.
          </p>

          {/* Pulse Divider Icon */}
          <div className="flex items-center justify-center gap-2 mt-4 text-[#C88A3F]">
            <span className="h-[1px] w-12 bg-amber-200" />
            <svg className="w-6 h-6 stroke-current fill-none" viewBox="0 0 24 24" strokeWidth="2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 12h4l2-6 4 12 2-6h6" />
            </svg>
            <span className="h-[1px] w-12 bg-amber-200" />
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Top Row: Age & Language */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            
            {/* Age Counter */}
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                Age <span className="text-amber-600">*</span>
              </label>
              <span className="text-[11px] text-stone-400 block mb-1.5">In years</span>
              <div className="flex items-center justify-between bg-stone-100/80 rounded-xl p-1 border border-stone-200">
                <button
                  type="button"
                  onClick={() => setAge((prev) => Math.max(1, prev - 1))}
                  className="w-9 h-9 flex items-center justify-center bg-white rounded-lg shadow-sm text-stone-600 hover:bg-stone-50 font-medium"
                >
                  −
                </button>
                <span className="text-sm font-semibold text-stone-700">
                  {age} <span className="text-xs font-normal text-stone-400">yrs</span>
                </span>
                <button
                  type="button"
                  onClick={() => setAge((prev) => Math.min(120, prev + 1))}
                  className="w-9 h-9 flex items-center justify-center bg-white rounded-lg shadow-sm text-stone-600 hover:bg-stone-50 font-medium"
                >
                  +
                </button>
              </div>
            </div>

            {/* Preferred Language */}
            <div>
              <label className="block text-xs font-semibold text-stone-700 mb-1">
                Preferred language <span className="text-amber-600">*</span>
              </label>
              <span className="text-[11px] text-stone-400 block mb-1.5">
                Questions will be shown in this language
              </span>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                required
                className="w-full h-11 px-3 bg-stone-100/80 border border-stone-200 rounded-xl text-xs text-stone-700 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-600"
              >
                <option value="" disabled>Choose a language</option>
                {LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Symptoms Section */}
          <div>
            <label className="block text-xs font-semibold text-stone-700 mb-0.5">
              Symptoms <span className="text-amber-600">*</span>
            </label>
            <span className="text-[11px] text-stone-400 block mb-3">
              Tap a common symptom or describe what you're experiencing
            </span>

            {/* Chips */}
            <div className="flex flex-wrap gap-2 mb-3">
              {COMMON_SYMPTOMS.map((symptom) => {
                const isSelected = selectedSymptoms.includes(symptom);
                return (
                  <button
                    key={symptom}
                    type="button"
                    onClick={() => toggleSymptom(symptom)}
                    className={`text-xs px-3.5 py-1.5 rounded-full border transition-all ${
                      isSelected
                        ? 'bg-amber-600 border-amber-600 text-white shadow-sm'
                        : 'bg-white border-stone-200 text-stone-600 hover:border-stone-300'
                    }`}
                  >
                    {symptom}
                  </button>
                );
              })}
            </div>

            {/* Free-text Description */}
            <textarea
              rows="4"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g. Dry cough for 3 days, mild fever in the evenings"
              className="w-full p-3.5 bg-stone-50 border border-stone-200 rounded-2xl text-xs text-stone-700 placeholder-stone-400 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-600 resize-none"
            />
          </div>

          {/* Footer & Submit Button */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
            <p className="text-[11px] text-stone-400 leading-snug max-w-xs text-center sm:text-left">
              This screening does not replace professional medical advice.
            </p>
            <button
              type="submit"
              disabled={isLoading}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 bg-[#D48D3B] hover:bg-[#B87528] text-white font-medium text-xs rounded-xl shadow-md shadow-amber-900/10 transition duration-150 disabled:opacity-50"
            >
              {isLoading ? 'Processing...' : 'Start Screening →'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}