import React from 'react';
import { AlertTriangle, Globe, PhoneCall, ShieldCheck } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-[#060D1C] border-t border-[#1B3158]/60 text-slate-400 text-xs py-8 mt-10 no-print">
      <div className="max-w-[1400px] mx-auto px-4 sm:px-6 lg:px-8 space-y-5">
        <div className="p-4 rounded-2xl bg-[#0D1B34]/70 border border-[#1B3158] flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3 text-center md:text-left">
            <div className="w-10 h-10 rounded-xl bg-red-500/15 text-red-400 flex items-center justify-center shrink-0">
              <PhoneCall className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-white text-sm">
                Lost money to digital payment fraud? Call 1930 immediately
              </div>
              <p className="text-[11px] text-slate-400">
                India National Cyber Crime Reporting Helpline (I4C, Ministry of Home Affairs).
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <a
              href="https://cybercrime.gov.in"
              target="_blank"
              rel="noopener noreferrer"
              className="cyber-button-secondary py-2 px-3 text-xs"
            >
              <Globe className="w-3.5 h-3.5 text-sky-400" />
              <span>cybercrime.gov.in</span>
            </a>
            <a href="tel:1930" className="cyber-button-danger py-2 px-3 text-xs font-bold">
              Dial 1930
            </a>
          </div>
        </div>

        <div className="flex items-start gap-2.5 p-3.5 rounded-xl bg-[#091326] border border-amber-500/20 text-[11px] leading-relaxed">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
          <p>
            <strong className="text-amber-300">Disclaimer:</strong> UPI SHIELD is a software engineering portfolio
            application for fraud-awareness and educational analysis. It is <strong>not</strong> affiliated with,
            certified by, or connected to NPCI, RBI, or any bank, and never processes real UPI payments.
            Risk thresholds (0–29 Low, 30–69 Suspicious, 70–100 High) are illustrative indicators evaluated on synthetic data.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row items-center justify-between gap-2 text-slate-500 text-[11px] pt-1">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-sky-500" />
            <span>© {new Date().getFullYear()} UPI SHIELD • Portfolio Edition v2.0</span>
          </div>
          <span>Zero UPI PIN / OTP Storage • SSRF-Safe Static URL Inspection</span>
        </div>
      </div>
    </footer>
  );
};
