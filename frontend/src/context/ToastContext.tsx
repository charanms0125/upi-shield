import React, { createContext, useCallback, useContext, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

type ToastType = 'success' | 'error' | 'info' | 'warning';

interface ToastItem {
  id: number;
  type: ToastType;
  message: string;
}

interface ToastContextType {
  showToast: (message: string, type?: ToastType) => void;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showToast = useCallback((message: string, type: ToastType = 'info') => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev.slice(-3), { id, type, message }]);
    setTimeout(() => dismiss(id), 4500);
  }, [dismiss]);

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div
        aria-live="polite"
        aria-atomic="true"
        className="fixed bottom-4 right-4 z-[70] flex flex-col gap-2 w-full max-w-sm px-4 sm:px-0 pointer-events-none"
      >
        {toasts.map((t) => {
          const styles = {
            success: 'bg-[#0B2320]/95 border-emerald-500/40 text-emerald-200',
            error: 'bg-[#260E16]/95 border-red-500/45 text-red-200',
            warning: 'bg-[#261D0C]/95 border-amber-500/45 text-amber-200',
            info: 'bg-[#0D1F3F]/95 border-sky-500/40 text-sky-100',
          }[t.type];
          const Icon = t.type === 'success' ? CheckCircle2 : t.type === 'error' || t.type === 'warning' ? AlertCircle : Info;
          return (
            <div
              key={t.id}
              className={`pointer-events-auto animate-slide-up flex items-start gap-2.5 px-4 py-3 rounded-xl border backdrop-blur-md shadow-2xl text-xs ${styles}`}
              role="status"
            >
              <Icon className="w-4 h-4 shrink-0 mt-0.5" />
              <p className="flex-1 leading-relaxed">{t.message}</p>
              <button
                type="button"
                onClick={() => dismiss(t.id)}
                className="opacity-70 hover:opacity-100 p-0.5"
                aria-label="Dismiss notification"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
};
