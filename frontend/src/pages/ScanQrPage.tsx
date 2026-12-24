import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import jsQR from 'jsqr';
import {
  AlertCircle,
  AlertTriangle,
  CreditCard,
  Image as ImageIcon,
  QrCode,
  RefreshCw,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import { analysisApi, getApiErrorMessage } from '../services/api';
import { QRAnalysisResponse } from '../types';
import { RiskMeter } from '../components/RiskMeter';
import { ExplainabilityCard } from '../components/ExplainabilityCard';
import { SimulatedPaymentModal } from '../components/SimulatedPaymentModal';

const SAMPLE_QRS = [
  {
    title: 'Fake KYC Token QR',
    payload: 'upi://pay?pa=sbi.helpline.nodal@ybl&pn=SBI+Verification+Officer&am=10.00&cu=INR&tn=KYC+Reactivation+Fee',
    badge: 'Risky Sample',
  },
  {
    title: 'Utility Bill Threat QR',
    payload: 'upi://pay?pa=electricity.bill.desk99@paytm&pn=BESCOM+Executive&am=1450.00&cu=INR&tn=Immediate+Power+Bill',
    badge: 'Utility Lure',
  },
  {
    title: 'Fake Refund QR',
    payload: 'upi://pay?pa=refund.desk.officer@okaxis&pn=PhonePe+Refund+Desk&am=4850.00&cu=INR&tn=Cashback+Disbursement',
    badge: 'Refund Trap',
  },
  {
    title: 'Sample Merchant QR',
    payload: 'upi://pay?pa=swiggy@icici&pn=Swiggy+Delivery&am=340.00&cu=INR&tn=Order+Payment',
    badge: 'Low Risk',
  },
];

interface ParsedPreview {
  raw: string;
  isUpi: boolean;
  pa?: string;
  pn?: string;
  am?: string;
  cu?: string;
  tn?: string;
}

function previewUpiPayload(raw: string): ParsedPreview {
  const trimmed = raw.trim();
  if (!trimmed.toLowerCase().startsWith('upi://pay')) {
    return { raw: trimmed, isUpi: false };
  }
  try {
    const u = new URL(trimmed);
    return {
      raw: trimmed,
      isUpi: true,
      pa: u.searchParams.get('pa') || undefined,
      pn: u.searchParams.get('pn') || undefined,
      am: u.searchParams.get('am') || undefined,
      cu: u.searchParams.get('cu') || 'INR',
      tn: u.searchParams.get('tn') || u.searchParams.get('tr') || undefined,
    };
  } catch {
    return { raw: trimmed, isUpi: false };
  }
}

export const ScanQrPage: React.FC = () => {
  const location = useLocation();
  const [qrInput, setQrInput] = useState('');
  const [decodedPreview, setDecodedPreview] = useState<ParsedPreview | null>(null);
  const [decodeStatus, setDecodeStatus] = useState('');
  const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [decoding, setDecoding] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<QRAnalysisResponse | null>(null);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);

  useEffect(() => {
    const payload = (location.state as any)?.demoPayload?.qr_data;
    if (payload) {
      setQrInput(payload);
      setDecodedPreview(previewUpiPayload(payload));
      setResult(null);
    }
  }, [location.state]);

  useEffect(() => {
    return () => {
      if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    };
  }, [imagePreviewUrl]);

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setResult(null);
    setDecodedPreview(null);

    const allowed = ['image/png', 'image/jpeg', 'image/webp'];
    if (!allowed.includes(file.type)) {
      setError('Unsupported file type. Please upload a PNG, JPEG, or WebP image.');
      return;
    }
    if (file.size === 0) {
      setError('Selected file is empty.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError('Image exceeds the 5 MB upload limit.');
      return;
    }

    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    const objUrl = URL.createObjectURL(file);
    setImagePreviewUrl(objUrl);
    setDecoding(true);
    setDecodeStatus('Decoding QR image locally in browser...');

    try {
      const img = new Image();
      img.src = objUrl;
      await new Promise<void>((resolve, reject) => {
        img.onload = () => resolve();
        img.onerror = () => reject(new Error('Could not read uploaded image.'));
      });

      const canvas = document.createElement('canvas');
      const maxDim = 1200;
      const scale = Math.min(1, maxDim / Math.max(img.width, img.height));
      canvas.width = Math.max(1, Math.round(img.width * scale));
      canvas.height = Math.max(1, Math.round(img.height * scale));
      const ctx = canvas.getContext('2d');
      if (!ctx) throw new Error('Canvas unavailable.');
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const code = jsQR(imageData.data, imageData.width, imageData.height);

      if (!code || !code.data) {
        setDecodeStatus('');
        setError('No readable QR code found in this image. Ensure the QR is clear and cropped, or paste the payload below.');
        return;
      }

      setQrInput(code.data);
      setDecodedPreview(previewUpiPayload(code.data));
      setDecodeStatus('QR decoded successfully. Review the extracted payment details below, then run risk assessment.');
    } catch (err: any) {
      setError(err?.message || 'Unable to decode QR image.');
      setDecodeStatus('');
    } finally {
      setDecoding(false);
    }
  };

  const handleDecodePreview = () => {
    setError('');
    setResult(null);
    if (!qrInput.trim()) return;
    setDecodedPreview(previewUpiPayload(qrInput));
    setDecodeStatus('Payload parsed. Review the details before running security assessment.');
  };

  const runQrAnalysis = async () => {
    if (!qrInput.trim()) return;
    setLoading(true);
    setError('');
    try {
      const res = await analysisApi.analyzeQR(qrInput.trim());
      setResult(res);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
          <QrCode className="w-3.5 h-3.5" />
          <span>UPI QR Code Scanner</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
          QR Code Decoder & Destination Risk Inspector
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 max-w-3xl">
          Upload a QR code image (decoded locally using jsQR) or paste a <code className="font-mono text-sky-300">upi://pay</code> URI.
          Always inspect decoded details before running risk assessment — UPI SHIELD never initiates payments automatically.
        </p>
      </div>

      {/* Warning Notice */}
      <div className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-500/30 text-xs text-amber-100 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <span>
          A valid UPI URI is <strong>not</strong> automatically trustworthy. Entering your UPI PIN after scanning a QR code always <strong>sends</strong> money — never receives refunds or cashback.
        </span>
      </div>

      {/* Sample Payloads */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {SAMPLE_QRS.map((sq) => (
          <button
            key={sq.title}
            type="button"
            onClick={() => {
              setQrInput(sq.payload);
              setDecodedPreview(previewUpiPayload(sq.payload));
              setDecodeStatus('Sample loaded — review decoded parameters before assessing risk.');
              setResult(null);
              setError('');
            }}
            className="text-left p-3 rounded-xl bg-[#0D1B34] hover:bg-[#112344] border border-[#1B3158] hover:border-sky-400/40 transition-all text-xs space-y-1"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-white truncate">{sq.title}</span>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-blue-600/20 text-sky-300 shrink-0">{sq.badge}</span>
            </div>
            <p className="text-[10px] font-mono text-slate-400 truncate">{sq.payload}</p>
          </button>
        ))}
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-950/35 border border-red-500/35 text-red-200 text-xs flex items-start gap-2" role="alert">
          <AlertCircle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-5">
          {/* Upload + Text Input Card */}
          <div className="cyber-card p-5 sm:p-6 space-y-4">
            <label
              htmlFor="qr-image-upload"
              className="flex flex-col items-center justify-center gap-2 p-6 border-2 border-dashed border-[#274375] hover:border-sky-400/60 rounded-2xl bg-[#091326] cursor-pointer transition-colors text-center"
            >
              <Upload className="w-6 h-6 text-sky-400" />
              <span className="text-xs font-semibold text-white">
                {decoding ? 'Decoding QR Image...' : 'Upload QR Code Image (PNG, JPEG, WebP • Max 5 MB)'}
              </span>
              <span className="text-[11px] text-slate-400">Decoded client-side — your image is not uploaded to third parties</span>
              <input
                id="qr-image-upload"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleImageUpload}
                className="sr-only"
              />
            </label>

            {imagePreviewUrl && (
              <div className="flex items-center gap-3 p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                <img src={imagePreviewUrl} alt="Uploaded QR preview" className="w-16 h-16 object-contain rounded-lg bg-white p-1" />
                <div className="text-xs text-slate-300 flex items-center gap-2">
                  <ImageIcon className="w-4 h-4 text-sky-400" />
                  <span>QR image loaded and inspected locally.</span>
                </div>
              </div>
            )}

            <div>
              <label htmlFor="qr-uri-input" className="fintech-label">Decoded QR Payload / UPI Payment URI</label>
              <textarea
                id="qr-uri-input"
                rows={3}
                value={qrInput}
                onChange={(e) => {
                  setQrInput(e.target.value);
                  setDecodedPreview(null);
                  setResult(null);
                }}
                placeholder="upi://pay?pa=recipient@bank&pn=Payee+Name&am=500&cu=INR"
                className="fintech-input font-mono text-xs"
              />
            </div>

            {decodeStatus && (
              <p className="text-xs text-emerald-300 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 shrink-0" />
                <span>{decodeStatus}</span>
              </p>
            )}

            <div className="flex flex-wrap gap-2.5">
              <button type="button" onClick={handleDecodePreview} disabled={!qrInput.trim()} className="cyber-button-secondary">
                Step 1: Preview Decoded Info
              </button>
              <button type="button" onClick={runQrAnalysis} disabled={loading || !qrInput.trim()} className="cyber-button-primary flex-1 sm:flex-initial">
                {loading && <RefreshCw className="w-4 h-4 animate-spin" />}
                <span>Step 2: Run Risk Assessment</span>
              </button>
            </div>
          </div>

          {/* Decoded Information Shown BEFORE Final Assessment */}
          {decodedPreview && (
            <div className="cyber-card p-5 space-y-3 border-sky-500/25">
              <div className="flex items-center justify-between border-b border-[#1B3158] pb-2.5">
                <h2 className="text-xs font-bold uppercase tracking-wider text-white">Decoded QR Parameters (Pre-Assessment)</h2>
                <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full border ${
                  decodedPreview.isUpi
                    ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                    : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
                }`}>
                  {decodedPreview.isUpi ? 'UPI URI Format' : 'Non-UPI / Unrecognized'}
                </span>
              </div>
              {decodedPreview.isUpi ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-[10px] uppercase text-slate-400">Payee Name (pn)</span>
                    <div className="font-semibold text-white mt-0.5">{decodedPreview.pn || 'Not Provided'}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-[10px] uppercase text-slate-400">UPI ID (pa)</span>
                    <div className="font-mono font-bold text-sky-300 mt-0.5 break-all">{decodedPreview.pa || 'Missing'}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-[10px] uppercase text-slate-400">Amount (am)</span>
                    <div className="font-mono font-bold text-white mt-0.5">
                      {decodedPreview.am ? `${decodedPreview.cu || 'INR'} ${decodedPreview.am}` : 'Open (payer enters amount)'}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-[#091326] border border-[#1B3158]">
                    <span className="text-[10px] uppercase text-slate-400">Note / Ref (tn / tr)</span>
                    <div className="text-slate-200 mt-0.5">{decodedPreview.tn || 'None'}</div>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-amber-200 font-mono break-all bg-[#091326] p-3 rounded-xl border border-amber-500/25">
                  {decodedPreview.raw}
                </p>
              )}
            </div>
          )}

          {result && (
            <ExplainabilityCard
              indicators={result.reasons}
              featureContributions={result.feature_contributions}
              recommendation={result.recommendation}
              category={result.category}
              scamType={result.is_valid_upi_qr ? 'UPI_QR_INSPECTION' : 'INVALID_OR_NON_UPI_QR'}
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
                QR Security Assessment
              </h2>
              <RiskMeter score={result.risk_score} category={result.category} size="lg" />
              <div className="p-3.5 rounded-xl bg-[#091326] border border-[#1B3158] text-xs space-y-2">
                <div className="flex justify-between">
                  <span className="text-slate-400">Valid UPI URI</span>
                  <span className={`font-mono font-bold ${result.is_valid_upi_qr ? 'text-emerald-300' : 'text-red-300'}`}>
                    {result.is_valid_upi_qr ? 'YES' : 'NO'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Destination VPA</span>
                  <span className="font-mono text-sky-300 truncate max-w-[180px]">{result.payee_upi || '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Pre-set Amount</span>
                  <span className="font-mono text-white">{result.amount ? `₹${result.amount.toLocaleString('en-IN')}` : 'Open'}</span>
                </div>
              </div>
              {result.safety_notice && (
                <p className="text-[11px] text-amber-200 bg-amber-950/20 border border-amber-500/25 rounded-xl p-3">
                  {result.safety_notice}
                </p>
              )}
              <button
                type="button"
                onClick={() => setPaymentModalOpen(true)}
                className="w-full cyber-button-secondary py-2.5"
              >
                <CreditCard className="w-4 h-4 text-sky-400" />
                <span>Test in SafePay Simulator</span>
              </button>
            </div>
          ) : (
            <div className="cyber-card p-10 text-center space-y-3 min-h-[300px] flex flex-col items-center justify-center">
              <QrCode className="w-10 h-10 text-slate-600" />
              <h3 className="text-sm font-semibold text-slate-300">Ready to Inspect QR</h3>
              <p className="text-xs text-slate-500 max-w-xs">
                Upload a QR image or select a sample payload to preview its decoded fields and run a security assessment.
              </p>
            </div>
          )}
        </div>
      </div>

      {result && (
        <SimulatedPaymentModal
          isOpen={paymentModalOpen}
          onClose={() => setPaymentModalOpen(false)}
          defaultRecipient={result.payee_name || 'Unknown Payee'}
          defaultUpiId={result.payee_upi || 'unknown@upi'}
          defaultAmount={result.amount || 500}
        />
      )}
    </div>
  );
};
