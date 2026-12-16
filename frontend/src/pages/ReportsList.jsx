import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  FileText, Sparkles, User, Clock, CheckCircle2, RefreshCw,
  ShieldAlert, RotateCcw, XCircle, Calendar, MapPin, X
} from 'lucide-react';
import toast from 'react-hot-toast';
import Card, { CardHeader } from '../components/Card';
import Button from '../components/Button';
import ReportCard from '../components/ReportCard';
import { reportService } from '../services/reportService';
import { candidateInterviewService } from '../services/candidateInterviewService';

export const ReportsList = () => {
  const { id } = useParams();
  const [completedInterviews, setCompletedInterviews] = useState([]);
  const [selectedInterviewId, setSelectedInterviewId] = useState(id || '');
  const [loadingList, setLoadingList] = useState(true);
  const [loadingReport, setLoadingReport] = useState(false);
  const [reportData, setReportData] = useState(null);
  const [questionsData, setQuestionsData] = useState([]);

  // HR Actions & Round 2 Modal State
  const [actionLoading, setActionLoading] = useState(false);
  const [isRound2ModalOpen, setIsRound2ModalOpen] = useState(false);
  const [round2Form, setRound2Form] = useState({ date: '', time: '', venue: '' });

  // 1. Fetch completed or cheating-rejected interviews
  const fetchInterviewsList = async () => {
    setLoadingList(true);
    try {
      const allInterviews = await candidateInterviewService.getScheduledInterviews();
      const completed = (allInterviews || []).filter(
        (i) =>
          i.status === 'COMPLETED' ||
          i.status === 'CHEATING_REJECTED' ||
          i.is_completed === true
      );
      setCompletedInterviews(completed);
      if (completed.length > 0) {
        setSelectedInterviewId((prev) => {
          const stillExists = completed.some((c) => c.id === prev);
          return stillExists ? prev : completed[0].id;
        });
      } else {
        setSelectedInterviewId('');
      }
    } catch (err) {
      console.warn('Error fetching interviews list for reports:', err);
      setCompletedInterviews([]);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    fetchInterviewsList();
  }, []);

  const loadReportDetails = async (interviewId) => {
    if (!interviewId) {
      setReportData(null);
      setQuestionsData([]);
      return;
    }
    setLoadingReport(true);
    try {
      const [report, questions] = await Promise.all([
        reportService.getReport(interviewId),
        reportService.getReportQuestions(interviewId),
      ]);
      setReportData(report);
      setQuestionsData(questions || []);
    } catch (err) {
      console.error('Error loading report details:', err);
      setReportData(null);
      setQuestionsData([]);
    } finally {
      setLoadingReport(false);
    }
  };

  // 2. Fetch specific report details when an interview is selected
  useEffect(() => {
    loadReportDetails(selectedInterviewId);
  }, [selectedInterviewId]);

  const handleAllowReexam = async () => {
    if (!selectedInterviewId) return;
    setActionLoading(true);
    try {
      const res = await reportService.allowReexam(selectedInterviewId);
      if (res?.email_sent === false) {
        toast.error(res.message || 'Re-exam enabled, but email failed to send.');
      } else {
        toast.success(res?.message || 'Re-exam enabled and email sent to candidate.');
      }
      await fetchInterviewsList();
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to enable re-exam.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRejectCandidate = async () => {
    if (!selectedInterviewId) return;
    setActionLoading(true);
    try {
      const res = await reportService.submitDecision(selectedInterviewId, {
        decision: 'REJECT',
      });
      if (res?.email_sent === false) {
        toast.error(res.message || 'Candidate rejected, but email failed to send.');
      } else {
        toast.success(res?.message || 'Candidate rejected and email sent.');
      }
      await loadReportDetails(selectedInterviewId);
      await fetchInterviewsList();
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to reject candidate.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRound2Submit = async (e) => {
    e.preventDefault();
    if (!round2Form.date || !round2Form.time || !round2Form.venue.trim()) {
      toast.error('Please enter Date, Time, and Venue.');
      return;
    }

    setActionLoading(true);
    try {
      const res = await reportService.submitDecision(selectedInterviewId, {
        decision: 'SHORTLIST_ROUND_2',
        date: round2Form.date,
        time: round2Form.time,
        venue: round2Form.venue.trim(),
      });
      if (res?.email_sent === false) {
        toast.error(res.message || 'Shortlisted for Round 2, but email failed to send.');
      } else {
        toast.success(res?.message || 'Shortlisted for Round 2 and email sent!');
      }
      setIsRound2ModalOpen(false);
      setRound2Form({ date: '', time: '', venue: '' });
      await loadReportDetails(selectedInterviewId);
      await fetchInterviewsList();
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to shortlist for Round 2.');
    } finally {
      setActionLoading(false);
    }
  };

  const isCheatingRejected =
    Boolean(reportData?.terminated_for_cheating) ||
    reportData?.status === 'CHEATING_REJECTED';

  return (
    <div className="space-y-6">
      {/* Top Header & Candidate Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <span>AI Evaluation Reports</span>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-primary-50 dark:bg-primary-950 text-primary-600 dark:text-primary-400 font-bold border border-primary-200 dark:border-primary-800">
              AI HR Team
            </span>
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Detailed candidate scorecards, proctoring status, and Round 2 shortlisting
          </p>
        </div>

        <div className="flex items-center gap-3">
          {completedInterviews.length > 0 && (
            <div className="flex items-center gap-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                <User className="w-4 h-4 text-slate-400" />
                <span>Select Candidate:</span>
              </div>
              <select
                value={selectedInterviewId}
                onChange={(e) => setSelectedInterviewId(e.target.value)}
                className="text-xs font-semibold rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 px-4 py-2.5 outline-none focus:border-primary-600 shadow-sm"
              >
                {completedInterviews.map((cand) => (
                  <option key={cand.id} value={cand.id}>
                    {cand.candidate_name} — {cand.job_title}
                    {cand.status === 'CHEATING_REJECTED' ? ' [Rejected for Cheating]' : ''}
                  </option>
                ))}
              </select>
            </div>
          )}

          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={fetchInterviewsList} isLoading={loadingList}>
            Refresh
          </Button>
        </div>
      </div>

      {loadingList ? (
        <div className="space-y-4">
          <div className="h-40 w-full rounded-3xl skeleton-shimmer" />
          <div className="h-64 w-full rounded-3xl skeleton-shimmer" />
        </div>
      ) : completedInterviews.length === 0 ? (
        /* Empty State: No Completed Interviews */
        <Card className="p-12 text-center space-y-4">
          <div className="w-16 h-16 rounded-full bg-amber-50 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400 mx-auto flex items-center justify-center border border-amber-200 dark:border-amber-800 shadow-md">
            <Clock className="w-8 h-8" />
          </div>
          <div className="space-y-1.5 max-w-md mx-auto">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">
              No Completed AI Interview Reports Yet
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Candidate interviews are currently in <strong className="text-slate-700 dark:text-slate-300">Scheduled</strong> status. Detailed AI evaluation scorecards, technical answer transcripts, and AI HR feedback will automatically populate here as soon as candidates complete their AI interview session.
            </p>
          </div>
        </Card>
      ) : loadingReport ? (
        <div className="space-y-4">
          <div className="h-40 w-full rounded-3xl skeleton-shimmer" />
          <div className="h-64 w-full rounded-3xl skeleton-shimmer" />
        </div>
      ) : isCheatingRejected ? (
        /* CHEATING REJECTED VIEW: ONLY show Rejected for Cheating + Re-Exam Option */
        <Card className="p-8 sm:p-10 border-2 border-rose-300 dark:border-rose-800 bg-rose-50/40 dark:bg-rose-950/20 text-center space-y-6 max-w-2xl mx-auto">
          <div className="w-20 h-20 rounded-full bg-rose-100 dark:bg-rose-950 text-rose-600 dark:text-rose-400 mx-auto flex items-center justify-center border border-rose-300 dark:border-rose-800 shadow-md">
            <ShieldAlert className="w-10 h-10" />
          </div>

          <div className="space-y-2">
            <span className="inline-block px-3 py-1 rounded-full text-[11px] font-extrabold uppercase tracking-wider bg-rose-100 dark:bg-rose-900/60 text-rose-700 dark:text-rose-300 border border-rose-300 dark:border-rose-700">
              Rejected for Cheating
            </span>
            <h3 className="text-2xl font-black text-slate-900 dark:text-white">
              {reportData?.candidate_name} — {reportData?.job_title}
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 max-w-md mx-auto leading-relaxed">
              {reportData?.report || 'This assessment was automatically terminated due to proctoring cheating violations.'}
            </p>
          </div>

          {Array.isArray(reportData?.cheating_events) && reportData.cheating_events.length > 0 && (
            <div className="text-left p-4 rounded-2xl bg-white dark:bg-slate-900 border border-rose-200 dark:border-rose-800/70 space-y-2">
              <p className="text-[11px] font-extrabold text-rose-600 dark:text-rose-400 uppercase tracking-wider">
                Recorded Proctoring Violations ({reportData.cheating_events.length})
              </p>
              <div className="max-h-40 overflow-y-auto space-y-1.5 text-xs font-mono">
                {reportData.cheating_events.map((ev, idx) => (
                  <div key={idx} className="flex items-start justify-between gap-3 py-1 border-b border-slate-100 dark:border-slate-800 last:border-0">
                    <span className="font-bold text-rose-600 dark:text-rose-400">{ev.event_type}</span>
                    <span className="text-slate-600 dark:text-slate-300 flex-1 text-right">{ev.details}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="pt-2">
            <Button
              variant="primary"
              size="md"
              icon={RotateCcw}
              onClick={handleAllowReexam}
              isLoading={actionLoading}
              className="bg-indigo-600 hover:bg-indigo-700 text-white font-bold border-0 px-6"
            >
              Allow Again Exam (Reset & Send Email)
            </Button>
          </div>
        </Card>
      ) : (
        <>
          {/* HR Decision Bar for Successful Exam */}
          <Card className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border border-slate-200 dark:border-slate-800">
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                  {reportData?.candidate_name || 'Candidate'} — {reportData?.job_title}
                </h3>
                {reportData?.application_status && (
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-extrabold uppercase border ${
                      reportData.application_status === 'ROUND_2_SCHEDULED'
                        ? 'bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800'
                        : reportData.application_status === 'REJECTED'
                        ? 'bg-rose-50 dark:bg-rose-950 text-rose-600 dark:text-rose-400 border-rose-200 dark:border-rose-800'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-700'
                    }`}
                  >
                    {reportData.application_status}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {reportData?.candidate_email} • Review scorecards below and send final Round 1 decision
              </p>
            </div>

            <div className="flex items-center gap-2.5 shrink-0">
              <Button
                variant="outline"
                size="sm"
                icon={XCircle}
                onClick={handleRejectCandidate}
                isLoading={actionLoading}
                className="text-rose-600 border-rose-200 hover:bg-rose-50 dark:border-rose-800 dark:hover:bg-rose-950/50 font-bold"
              >
                Reject
              </Button>
              <Button
                variant="primary"
                size="sm"
                icon={CheckCircle2}
                onClick={() => setIsRound2ModalOpen(true)}
                isLoading={actionLoading}
                className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold border-0"
              >
                Shortlist for Round 2
              </Button>
            </div>
          </Card>

          {/* Executive Score Cards */}
          <ReportCard report={reportData} />

          {/* AI Executive Summary Card */}
          <Card className="space-y-3">
            <CardHeader
              title="AI Executive Evaluation Overview"
              subtitle="Generated automatically by AI HR Engine"
              action={<Sparkles className="w-4 h-4 text-primary-500" />}
            />
            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-800 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
              {reportData?.report || 'Evaluation overview pending.'}
            </div>
          </Card>

          {/* Question by Question Answer & AI Feedback Breakdown */}
          <div className="space-y-4">
            <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <FileText className="w-4 h-4 text-primary-600" />
              <span>Detailed Question & Answer Evaluation</span>
            </h3>

            {questionsData.length === 0 ? (
              <Card className="p-6 text-center text-xs text-slate-400">
                No submitted responses recorded for this interview session yet.
              </Card>
            ) : (
              <div className="space-y-6">
                {/* Separate MCQs vs Coding Challenge */}
                {(() => {
                  const mcqItems = questionsData.filter((q) => !q.question.includes('Section B') && !q.question.includes('two_sum'));
                  const codingItems = questionsData.filter((q) => q.question.includes('Section B') || q.question.includes('two_sum'));

                  // Sort MCQs by question number (Q1..Q10)
                  mcqItems.sort((a, b) => {
                    const matchA = a.question.match(/Q(\d+)\/10/);
                    const matchB = b.question.match(/Q(\d+)\/10/);
                    const numA = matchA ? parseInt(matchA[1], 10) : 99;
                    const numB = matchB ? parseInt(matchB[1], 10) : 99;
                    return numA - numB;
                  });

                  const sortedQuestions = [...mcqItems, ...codingItems];

                  return sortedQuestions.map((item, idx) => {
                    let cleanQuestion = item.question;
                    if (typeof cleanQuestion === 'string' && cleanQuestion.trim().startsWith('{')) {
                      try {
                        cleanQuestion = JSON.parse(cleanQuestion).question || cleanQuestion;
                      } catch (e) {}
                    }

                    const isCoding = cleanQuestion.includes('Section B') || cleanQuestion.includes('two_sum');
                    const itemScore = item.score !== undefined && item.score !== null ? Math.round(item.score) : 0;
                    const isPassed = itemScore >= 70;

                    return (
                      <Card key={item.id || idx} className="p-6 space-y-4 relative overflow-hidden border border-slate-200/80 dark:border-slate-800 shadow-sm hover:shadow-md transition-all">
                        {/* Top Question Header */}
                        <div className="flex flex-col sm:flex-row sm:items-start justify-between pb-3 border-b border-slate-100 dark:border-slate-850 gap-3">
                          <div className="space-y-1.5 flex-1">
                            <div className="flex items-center gap-2">
                              <span className={`px-3 py-1 rounded-xl text-[10px] font-extrabold uppercase tracking-wider border ${
                                isCoding
                                  ? 'bg-indigo-50 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 border-indigo-200 dark:border-indigo-800'
                                  : 'bg-primary-50 dark:bg-primary-950 text-primary-600 dark:text-primary-400 border-primary-200 dark:border-primary-800'
                              }`}>
                                {isCoding ? 'Section B — Hands-On Coding Challenge' : `Section A — Question ${idx + 1} of 10`}
                              </span>
                            </div>
                            <h4 className="text-sm font-bold text-slate-900 dark:text-white leading-relaxed pt-1">
                              {cleanQuestion}
                            </h4>
                          </div>

                          <div className="shrink-0">
                            <span className={`px-4 py-1.5 rounded-2xl text-xs font-extrabold border shadow-xs flex items-center gap-1.5 ${
                              isPassed
                                ? 'bg-emerald-50 dark:bg-emerald-950/80 text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800'
                                : 'bg-red-50 dark:bg-red-950/80 text-red-600 dark:text-red-400 border-red-200 dark:border-red-800'
                            }`}>
                              <span>Score: {itemScore}/100</span>
                            </span>
                          </div>
                        </div>

                        {/* Candidate Response Window */}
                        <div className="space-y-1.5">
                          <p className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
                            <span>{isCoding ? 'Submitted Python Solution Code:' : 'Candidate Selected Choice:'}</span>
                            {isCoding && <span className="text-[10px] text-emerald-500 font-mono font-bold">python 3</span>}
                          </p>

                          <div className={`p-4 rounded-2xl text-xs leading-relaxed font-mono whitespace-pre-wrap border ${
                            isCoding
                              ? 'bg-slate-950 text-emerald-400 border-slate-800 shadow-inner'
                              : isPassed
                              ? 'bg-emerald-50/50 dark:bg-slate-850/60 border-emerald-200/60 dark:border-slate-700 text-slate-900 dark:text-slate-100 font-bold'
                              : 'bg-red-50/50 dark:bg-slate-850/60 border-red-200/60 dark:border-slate-700 text-slate-900 dark:text-slate-100'
                          }`}>
                            {item.answer || 'No response provided.'}
                          </div>
                        </div>

                        {/* AI HR Evaluation Critique */}
                        <div className="space-y-1.5 pt-1">
                          <p className="text-[11px] font-bold text-purple-600 dark:text-purple-400 uppercase tracking-wider flex items-center gap-1.5">
                            <Sparkles className="w-3.5 h-3.5 text-purple-500" />
                            <span>AI HR Evaluation Feedback & Test Critique:</span>
                          </p>
                          <div className="p-4 rounded-2xl bg-purple-50/50 dark:bg-purple-950/30 border border-purple-100 dark:border-purple-900/50 text-xs text-purple-950 dark:text-purple-200 leading-relaxed whitespace-pre-wrap">
                            {item.feedback || 'No feedback recorded yet.'}
                          </div>
                        </div>
                      </Card>
                    );
                  });
                })()}
              </div>
            )}
          </div>
        </>
      )}

      {/* Shortlist for Round 2 Modal (Date, Time, Venue) */}
      <AnimatePresence>
        {isRound2ModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-md bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden"
            >
              <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                    Shortlist for Round 2
                  </h3>
                  <p className="text-xs text-slate-500">
                    Send Round 2 schedule to {reportData?.candidate_name}
                  </p>
                </div>
                <button
                  onClick={() => setIsRound2ModalOpen(false)}
                  className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <form onSubmit={handleRound2Submit} className="p-6 space-y-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-emerald-500" />
                    <span>Interview Date</span>
                  </label>
                  <input
                    type="date"
                    required
                    value={round2Form.date}
                    onChange={(e) => setRound2Form({ ...round2Form, date: e.target.value })}
                    className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white outline-none focus:border-emerald-500"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-emerald-500" />
                    <span>Interview Time</span>
                  </label>
                  <input
                    type="time"
                    required
                    value={round2Form.time}
                    onChange={(e) => setRound2Form({ ...round2Form, time: e.target.value })}
                    className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white outline-none focus:border-emerald-500"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-bold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5 text-emerald-500" />
                    <span>Venue / Meeting Link</span>
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Conference Room B or https://meet.google.com/..."
                    value={round2Form.venue}
                    onChange={(e) => setRound2Form({ ...round2Form, venue: e.target.value })}
                    className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white outline-none focus:border-emerald-500"
                  />
                </div>

                <div className="pt-2 flex items-center justify-end gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setIsRound2ModalOpen(false)}
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    isLoading={actionLoading}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold border-0"
                  >
                    Confirm & Send Mail
                  </Button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default ReportsList;
