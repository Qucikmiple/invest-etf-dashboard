import type { LLMRecommend } from '../types';
import { Sparkles, ChevronRight } from 'lucide-react';

const rankColors = [
  'bg-rose-500',
  'bg-orange-500',
  'bg-amber-500',
  'bg-emerald-500',
  'bg-cyan-500',
];

export default function LLMRecommend({ data }: { data: LLMRecommend[] }) {
  return (
    <div className="bg-white rounded-2xl shadow-sm border border-slate-100 p-6">
      <div className="flex items-center gap-2 mb-5">
        <Sparkles className="text-warm" size={22} />
        <h3 className="text-lg font-semibold text-slate-800">热点推荐 TOP5</h3>
        <span className="ml-auto text-xs text-slate-400 bg-slate-50 px-2 py-1 rounded-full">
          LLM基于当日热点分析
        </span>
      </div>
      <div className="space-y-3">
        {data.map((item, idx) => (
          <div
            key={item.code}
            className="relative flex items-start gap-4 rounded-xl border border-slate-100 p-4 bg-slate-50/40 hover:bg-white hover:shadow-sm transition-all group"
          >
            <div className={`w-1 self-stretch rounded-full ${rankColors[idx]}`} />
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold text-slate-800">{item.name}</span>
                <span className="font-mono text-xs text-slate-400">{item.code}</span>
                <span className="text-xs px-1.5 py-0.5 rounded bg-white border border-slate-100 text-slate-500">
                  {item.category}
                </span>
              </div>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">{item.reason}</p>
            </div>
            <div className="flex items-center self-center">
              <span className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold text-white ${rankColors[idx]}`}>
                {item.rank}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
