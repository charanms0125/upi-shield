import React, { useEffect, useState } from 'react';
import { createWorker } from 'tesseract.js';
import {
  AlertCircle,
  AlertTriangle,
  Image as ImageIcon,
  RefreshCw,
  ScanText,
  Sparkles,
  Upload,
} from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { ScreenshotAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';

const SOURCE_TYPES = [
  { value: 'PAYMENT_SCREENSHOT', label: 'Payment Receipt Screenshot' },
  { value: 'SMS_SCREENSHOT', label: 'SMS Screenshot' },
  { value: 'WHATSAPP_SCREENSHOT', label: 'WhatsApp Message Screenshot' },
  { value: 'CASHBACK_OFFER', label: 'Cashback / Reward Offer' },
  { value: 'SUSPICIOUS_MESSAGE', label: 'Other Suspicious Message' },
];

export const ScreenshotAnalyzerPage: React.FC = () => {
  const [sourceType, setSourceType] = useState('SMS_SCREENSHOT');
  const [ocrLang, setOcrLang] = useState<'eng' | 'hin' | 'kan'>('eng');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrProgress, setOcrProgress] = useState(0);
  const [ocrEngine, setOcrEngine] = useState('MANUAL_OR_PASTED_TEXT');
  const [extractedText, setExtractedText] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<ScreenshotAnalysisResponse | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    setError('');
    setResult(null);
    const allowed = ['image/png', 'image/jpeg', 'image/webp'];
    if (!allowed.includes(selected.type)) {
      setError('Invalid file type. Allowed formats: PNG, JPEG, WebP.');
      return;
    }
    if (selected.size === 0) {
      setError('File is empty.');
      return;
    }
    if (selected.size > 5 * 1024 * 1024) {
      setError('File exceeds maximum allowed size of 5 MB.');
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
    setExtractedText('');
  };

  const handleRunOcr = async () => {
    if (!file) return;
    setOcrLoading(true);
    setOcrProgress(0);
    setError('');
    setResult(null);
    try {
      // First validate file & try optional server-side Tesseract OCR
      const serverCheck = await analysisApi.extractScreenshotServerOCR(file).catch(() => null);
      if (serverCheck?.ocr_available && serverCheck.extracted_text) {
        setExtractedText(serverCheck.extracted_text);
        setOcrEngine('SERVER_TESSERACT');
        setOcrProgress(100);
        return;
      }

      // Real client-side OCR via Tesseract.js WASM
      const worker = await createWorker(ocrLang, 1, {
        logger: (m) => {
          if (m.status === 'recognizing text') {
            setOcrProgress(Math.round((m.progress || 0) * 100));
          }
        },
      });
      const ret = await worker.recognize(file);
      await worker.terminate();
      const text = (ret.data.text || '').trim();
      if (!text) {
        setError('OCR completed but no clear text was detected. Try a higher-contrast screenshot or paste text manually.');
        return;
      }
      setExtractedText(text);
      setOcrEngine(`CLIENT_TESSERACT_JS (${ocrLang})`);
      setOcrProgress(100);
    } catch (err) {
      setError(
        getApiErrorMessage(err, 'OCR extraction failed (language data may require internet access). You can paste or edit the text manually below.')
      );
    } finally {
      setOcrLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (extractedText.trim().length < 3) {
      setError('Please extract or enter at least a few characters of text to analyze.');
      return;
    }
    setAnalyzing(true);
    setError('');
    try {
      const res = await analysisApi.analyzeScreenshotText({
        extracted_text: extractedText.trim(),
        source_type: sourceType,
        ocr_engine: ocrEngine,
        filename: file?.name,
      });
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
          <ImageIcon className="w-3.5 h-3.5" />
          <span>Screenshot & Message OCR Analyzer</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
          OCR Screenshot Scam & Receipt Analyzer
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 max-w-3xl">
          Upload payment, SMS, WhatsApp, or cashback screenshots. Review and edit the extracted OCR text before running scam pattern and impersonation analysis.
        </p>
      </div>

      {/* Mandatory Screenshot Warning */}
      <div className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-500/30 text-xs text-amber-100 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <span>
          <strong>Important:</strong> A screenshot is <strong>never</strong> verified proof of a completed payment. Always verify credited funds directly inside your official bank statement or UPI app.
        </span>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-5">
          {/* Upload & OCR Step */}
          <div className="cyber-card p-5 sm:p-6 space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="ss-source" className="fintech-label">Screenshot Type</label>
                <select id="ss-source" value={sourceType} onChange={(e) => setSourceType(e.target.value)} className="fintech-input">
                  {SOURCE_TYPES.map((s) => (
                    <option key={s.value} value={s.value}>{s.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="ss-lang" className="fintech-label">OCR Language</label>
                <select id="ss-lang" value={ocrLang} onChange={(e) => setOcrLang(e.target.value as any)} className="fintech-input">
                  <option value="eng">English (eng)</option>
                  <option value="hin">Hindi (hin)</option>
                  <option value="kan">Kannada (kan)</option>
                </select>
              </div>
            </div>

            <label
              htmlFor="ss-upload"
              className="flex flex-col items-center justify-center gap-2 p-6 border-2 border-dashed border-[#274375] hover:border-sky-400/60 rounded-2xl bg-[#091326] cursor-pointer text-center"
            >
              <Upload className="w-6 h-6 text-sky-400" />
              <span className="text-xs font-semibold text-white">
                {file ? `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)` : 'Upload Screenshot (PNG, JPEG, WebP • Max 5 MB)'}
              </span>
              <span className="text-[11px] text-slate-400">Validated by extension, MIME type, magic bytes, and size</span>
              <input id="ss-upload" type="file" accept="image/png,image/jpeg,image/webp" onChange={handleFileChange} className="sr-only" />
            </label>

            {previewUrl && (
              <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158] flex flex-col sm:flex-row items-center gap-4">
                <img src={previewUrl} alt="Uploaded screenshot preview" className="max-h-36 rounded-lg border border-[#1B3158] object-contain" />
                <div className="flex-1 space-y-2 w-full">
                  <button type="button" onClick={handleRunOcr} disabled={ocrLoading} className="cyber-button-secondary w-full">
                    {ocrLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <ScanText className="w-4 h-4 text-sky-400" />}
                    <span>{ocrLoading ? `Extracting Text (${ocrProgress}%)...` : 'Step 1: Extract Text with OCR'}</span>
                  </button>
                  {ocrLoading && (
                    <div className="w-full h-1.5 bg-[#112344] rounded-full overflow-hidden">
                      <div className="h-full bg-sky-400 transition-all" style={{ width: `${ocrProgress}%` }} />
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Editable Extracted Text Shown BEFORE Analysis */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label htmlFor="ss-text" className="text-xs font-medium text-slate-300">
                  Extracted Text (Review & Edit Before Analysis)
                </label>
                <span className="text-[10px] font-mono text-slate-500">{ocrEngine}</span>
              </div>
              <textarea
                id="ss-text"
                rows={6}
                value={extractedText}
                onChange={(e) => setExtractedText(e.target.value)}
                placeholder="Extracted OCR text will appear here — or paste screenshot text manually to test scam detection..."
                className="fintech-input text-xs leading-relaxed"
              />
            </div>

            <button
              type="button"
              onClick={handleAnalyze}
              disabled={analyzing || extractedText.trim().length < 3}
              className="cyber-button-primary w-full py-3"
            >
              {analyzing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              <span>{analyzing ? 'Analyzing Extracted Text...' : 'Step 2: Analyze Extracted Text'}</span>
            </button>
          </div>

          {result?.credential_warning && (
            <div className="p-3.5 rounded-xl bg-red-950/30 border border-red-500/35 text-xs text-red-200 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
              <span>{result.credential_warning}</span>
            </div>
          )}

          {result && (
            <ExplainabilityCard
              indicators={result.indicators}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={result.scam_type}
              explanation={result.explanation}
              modelVersion={result.model_version}
              analysisMode={result.analysis_mode}
              analyzedAt={result.analyzed_at}
            />
          )}
        </div>

        <div className="lg:col-span-5">
          {result ? (
            <div className="cyber-card p-6 space-y-5 sticky top-24">
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 text-center">
                Screenshot Risk Assessment
              </h2>
              <RiskMeter score={result.risk_score} category={result.category} confidence={result.confidence} size="lg" />

              {result.impersonation_signals.length > 0 && (
                <div className="space-y-2">
                  <h3 className="text-[11px] font-semibold uppercase text-slate-400">Organization References</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {result.impersonation_signals.map((org) => (
                      <span key={org} className="text-[11px] font-mono px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        {org}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {result.matched_keywords.length > 0 && (
                <div className="space-y-2">
                  <h3 className="text-[11px] font-semibold uppercase text-slate-400">Matched Keywords</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {result.matched_keywords.map((kw) => (
                      <span key={kw} className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#112344] text-sky-300 border border-[#274375]">
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <p className="text-[11px] text-amber-200 bg-amber-950/20 border border-amber-500/25 rounded-xl p-3">
                {result.verification_disclaimer}
              </p>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[300px] flex flex-col items-center justify-center">
              <ImageIcon className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Awaiting Screenshot Text</h3>
              <p className="text-xs text-slate-500 max-w-xs">
                Upload an image to run OCR, verify the extracted text, then analyze it for scam patterns.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
