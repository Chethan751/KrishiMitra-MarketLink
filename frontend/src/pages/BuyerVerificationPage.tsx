import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  X,
  RefreshCw,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { StatusNotice } from '../components/common/StatusNotice';
import { buyerService } from '../services/buyerService';
import { BuyerProfile } from '../types/buyer';

export const BuyerVerificationPage: React.FC = () => {
  const [buyers, setBuyers] = useState<BuyerProfile[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [statusFilter, setStatusFilter] = useState<string>('pending_verification');
  const [selectedBuyer, setSelectedBuyer] = useState<BuyerProfile | null>(null);
  const [actionLoading, setActionLoading] = useState<boolean>(false);

  // Action dialog state
  const [actionModal, setActionModal] = useState<{
    type: 'approve' | 'reject' | 'request_info' | 'suspend' | null;
    reason: string;
    badge: string;
    source: string;
    notes: string;
  }>({
    type: null,
    reason: '',
    badge: 'APMC Licensed Trader',
    source: 'KSAMB Registered License Verification',
    notes: '',
  });

  const fetchQueue = async () => {
    setLoading(true);
    try {
      const res = await buyerService.getReviewQueue(
        statusFilter !== 'all' ? statusFilter : undefined,
        undefined,
        'reviewer'
      );
      setBuyers(res.items || []);
    } catch (err: any) {
      console.error(err);
      alert('Failed to load review queue: ' + (err?.message || 'Access error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQueue();
  }, [statusFilter]);

  const handleOpenDetail = async (buyerId: number) => {
    try {
      const detail = await buyerService.getReviewDetail(buyerId, 'reviewer');
      setSelectedBuyer(detail);
    } catch (err: any) {
      alert('Failed to fetch buyer review details: ' + (err?.message || 'Error'));
    }
  };

  const handleExecuteAction = async () => {
    if (!selectedBuyer || !actionModal.type) return;

    if (actionModal.type === 'reject' && !actionModal.reason.trim()) {
      alert('A clear rejection reason is mandatory.');
      return;
    }

    setActionLoading(true);
    try {
      if (actionModal.type === 'approve') {
        await buyerService.approveBuyer(
          selectedBuyer.id,
          {
            verification_badge: actionModal.badge,
            verification_source: actionModal.source,
            reason: actionModal.reason || 'Verified against official market records.',
          },
          'admin'
        );
      } else if (actionModal.type === 'reject') {
        await buyerService.rejectBuyer(selectedBuyer.id, actionModal.reason.trim(), 'admin');
      } else if (actionModal.type === 'request_info') {
        await buyerService.requestInformation(selectedBuyer.id, actionModal.notes.trim() || 'Additional documents required.', 'reviewer');
      }

      setActionModal({ type: null, reason: '', badge: '', source: '', notes: '' });
      setSelectedBuyer(null);
      await fetchQueue();
    } catch (err: any) {
      alert('Action failed: ' + (err?.message || 'Server error'));
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/buyers" className="p-1.5 text-gray-400 hover:text-gray-600 rounded-md">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-extrabold text-gray-900">
                Buyer Verification Queue
              </h1>
              <Badge variant="blue" size="sm">Admin / Reviewer Queue</Badge>
            </div>
            <p className="text-xs text-gray-500 mt-0.5">
              Review statutory evidence, APMC trade licenses, FPO registrations, and audit logs before authorizing public discovery.
            </p>
          </div>
        </div>

        <button
          onClick={fetchQueue}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh Queue</span>
        </button>
      </div>

      <StatusNotice type="info" title="Zero Fabrication Standard">
        Administrative verification must confirm authentic government documentation (KSAMB APMC License, ReMS UTL, FSSAI FoSCoS, or MCA CIN). No buyer can be marked verified without verifiable evidence.
      </StatusNotice>

      {/* Filter Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 pb-2">
        <div className="flex flex-wrap gap-2 text-xs">
          {[
            { id: 'pending_verification', label: 'Pending Verification' },
            { id: 'under_review', label: 'Under Review' },
            { id: 'verified', label: 'Verified' },
            { id: 'rejected', label: 'Rejected' },
            { id: 'suspended', label: 'Suspended' },
            { id: 'all', label: 'All Statuses' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setStatusFilter(tab.id)}
              className={`px-3 py-1.5 rounded-lg font-semibold transition-colors ${
                statusFilter === tab.id
                  ? 'bg-emerald-600 text-white shadow-sm'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Queue List Table */}
      <Card noPadding>
        {loading ? (
          <div className="py-16 text-center text-sm text-gray-500">
            <RefreshCw className="w-6 h-6 text-emerald-600 animate-spin mx-auto mb-2" />
            Loading review queue...
          </div>
        ) : buyers.length === 0 ? (
          <div className="py-16 text-center text-sm text-gray-500">
            No buyers found matching review status '{statusFilter}'.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-left text-xs">
              <thead className="bg-gray-50 font-semibold text-gray-600">
                <tr>
                  <th className="px-4 py-3">Buyer / Entity</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">District</th>
                  <th className="px-4 py-3">Registration #</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Crops</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {buyers.map((b) => (
                  <tr key={b.id} className="hover:bg-gray-50/80">
                    <td className="px-4 py-3">
                      <div className="font-bold text-gray-900">{b.business_name}</div>
                      <div className="font-mono text-[10px] text-gray-400">{b.buyer_code}</div>
                    </td>
                    <td className="px-4 py-3 text-gray-700">{b.buyer_type}</td>
                    <td className="px-4 py-3 text-gray-700">{b.district}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-gray-600">
                      {b.registration_number || '—'}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-block px-2 py-0.5 rounded text-[11px] font-semibold ${
                          b.verification_status === 'verified'
                            ? 'bg-emerald-50 text-emerald-800'
                            : b.verification_status === 'pending_verification'
                            ? 'bg-amber-50 text-amber-800'
                            : b.verification_status === 'under_review'
                            ? 'bg-blue-50 text-blue-800'
                            : 'bg-red-50 text-red-800'
                        }`}
                      >
                        {b.verification_status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {b.crops.slice(0, 2).map((c) => (
                          <span key={c.id} className="px-1.5 py-0.5 bg-slate-100 text-slate-700 rounded text-[10px]">
                            {c.crop_name}
                          </span>
                        ))}
                        {b.crops.length > 2 && (
                          <span className="text-[10px] text-gray-400">+{b.crops.length - 2}</span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => handleOpenDetail(b.id)}
                        className="px-2.5 py-1 text-xs font-semibold bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded border border-emerald-200"
                      >
                        Inspect & Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Detailed Inspection Modal */}
      {selectedBuyer && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-start justify-between pb-3 border-b border-gray-100">
              <div>
                <h3 className="text-xl font-bold text-gray-900">{selectedBuyer.business_name}</h3>
                <div className="flex items-center gap-2 mt-1">
                  <span className="font-mono text-xs text-gray-500">{selectedBuyer.buyer_code}</span>
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-100 font-semibold">{selectedBuyer.buyer_type}</span>
                  <span className="text-xs px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 font-semibold">
                    Status: {selectedBuyer.verification_status}
                  </span>
                </div>
              </div>
              <button onClick={() => setSelectedBuyer(null)} className="p-1 text-gray-400 hover:text-gray-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Profile Overview */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs bg-slate-50 p-4 rounded-lg">
              <div>
                <span className="font-semibold text-gray-500 block">District & Taluk</span>
                <span className="text-gray-900 font-medium">{selectedBuyer.district}, {selectedBuyer.taluk || '—'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-500 block">Statutory Registration #</span>
                <span className="text-gray-900 font-mono font-medium">{selectedBuyer.registration_number || 'None provided'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-500 block">Private Contact Person</span>
                <span className="text-gray-900 font-medium">{selectedBuyer.contact_person || '—'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-500 block">Private Phone</span>
                <span className="text-gray-900 font-medium">{selectedBuyer.contact_phone || '—'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-500 block">Private Email</span>
                <span className="text-gray-900 font-medium">{selectedBuyer.contact_email || '—'}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-500 block">Public Phone</span>
                <span className="text-gray-900 font-medium">{selectedBuyer.public_phone || 'Not authorized'}</span>
              </div>
            </div>

            {/* Submitted Verification Documents */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">
                Submitted Verification Evidence ({selectedBuyer.verification_documents?.length || 0})
              </h4>
              {selectedBuyer.verification_documents && selectedBuyer.verification_documents.length > 0 ? (
                <div className="space-y-2">
                  {selectedBuyer.verification_documents.map((doc) => (
                    <div key={doc.id} className="p-3 border rounded-lg flex items-center justify-between text-xs bg-white">
                      <div>
                        <span className="font-bold text-gray-800">{doc.document_type}</span>
                        <p className="font-mono text-gray-600 text-[11px] mt-0.5">Ref: {doc.document_reference || 'N/A'}</p>
                      </div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-50 text-blue-800">
                        {doc.review_status}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-gray-400 italic">No documentary proofs attached.</p>
              )}
            </div>

            {/* Audit History */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">
                Immutable Lifecycle Audit Log
              </h4>
              <div className="space-y-1.5 max-h-36 overflow-y-auto">
                {selectedBuyer.audit_logs && selectedBuyer.audit_logs.length > 0 ? (
                  selectedBuyer.audit_logs.map((log) => (
                    <div key={log.id} className="text-[11px] p-2 bg-gray-50 rounded border border-gray-100 flex items-start justify-between">
                      <div>
                        <span className="font-bold text-gray-800">{log.action}</span>
                        {log.previous_status && log.new_status && (
                          <span className="text-gray-500 ml-1">({log.previous_status} → {log.new_status})</span>
                        )}
                        {log.reason && <p className="text-gray-600 italic mt-0.5">"{log.reason}"</p>}
                      </div>
                      <div className="text-right text-[10px] text-gray-400">
                        <span>by {log.performed_by}</span>
                        <div className="text-[9px]">{new Date(log.created_at).toLocaleString()}</div>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-gray-400 italic">No audit records recorded.</p>
                )}
              </div>
            </div>

            {/* Review Decision Buttons */}
            <div className="pt-4 border-t border-gray-100 flex flex-wrap justify-end gap-2">
              <button
                type="button"
                onClick={() => setActionModal({ type: 'reject', reason: '', badge: '', source: '', notes: '' })}
                className="px-3.5 py-1.5 text-xs font-bold bg-red-50 text-red-700 hover:bg-red-100 rounded-lg border border-red-200"
              >
                Reject Application
              </button>
              <button
                type="button"
                onClick={() => setActionModal({ type: 'request_info', reason: '', badge: '', source: '', notes: '' })}
                className="px-3.5 py-1.5 text-xs font-bold bg-amber-50 text-amber-800 hover:bg-amber-100 rounded-lg border border-amber-200"
              >
                Request Information
              </button>
              <button
                type="button"
                onClick={() => setActionModal({ type: 'approve', reason: '', badge: 'APMC Licensed Trader', source: 'KSAMB Regulatory Records', notes: '' })}
                className="px-4 py-1.5 text-xs font-bold bg-emerald-600 text-white hover:bg-emerald-700 rounded-lg shadow-sm"
              >
                Approve & Verify
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Action Dialog */}
      {actionModal.type && selectedBuyer && (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="bg-white rounded-xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <h3 className="text-base font-bold text-gray-900">
              {actionModal.type === 'approve' && 'Confirm Buyer Approval'}
              {actionModal.type === 'reject' && 'Reject Buyer Application'}
              {actionModal.type === 'request_info' && 'Request Additional Information'}
            </h3>

            {actionModal.type === 'approve' && (
              <div className="space-y-3 text-xs">
                <div>
                  <label className="block font-semibold text-gray-700 mb-1">Verification Badge Title</label>
                  <input
                    type="text"
                    value={actionModal.badge}
                    onChange={(e) => setActionModal({ ...actionModal, badge: e.target.value })}
                    className="w-full p-2 border rounded"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-gray-700 mb-1">Statutory Verification Source</label>
                  <input
                    type="text"
                    value={actionModal.source}
                    onChange={(e) => setActionModal({ ...actionModal, source: e.target.value })}
                    className="w-full p-2 border rounded"
                  />
                </div>
              </div>
            )}

            {actionModal.type === 'reject' && (
              <div className="space-y-2 text-xs">
                <label className="block font-semibold text-gray-700">Mandatory Rejection Rationale *</label>
                <textarea
                  rows={3}
                  required
                  value={actionModal.reason}
                  onChange={(e) => setActionModal({ ...actionModal, reason: e.target.value })}
                  placeholder="Explain why this application was denied..."
                  className="w-full p-2 border border-red-300 rounded focus:ring-1 focus:ring-red-500"
                />
              </div>
            )}

            {actionModal.type === 'request_info' && (
              <div className="space-y-2 text-xs">
                <label className="block font-semibold text-gray-700">Information / Documents Required *</label>
                <textarea
                  rows={3}
                  value={actionModal.notes}
                  onChange={(e) => setActionModal({ ...actionModal, notes: e.target.value })}
                  placeholder="Specify the license renewal or clarification needed..."
                  className="w-full p-2 border rounded"
                />
              </div>
            )}

            <div className="flex justify-end gap-2 pt-3">
              <button
                type="button"
                onClick={() => setActionModal({ type: null, reason: '', badge: '', source: '', notes: '' })}
                className="px-3 py-1.5 text-xs text-gray-600 hover:bg-gray-100 rounded"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={actionLoading}
                onClick={handleExecuteAction}
                className="px-4 py-1.5 text-xs font-bold bg-emerald-600 text-white rounded hover:bg-emerald-700 disabled:opacity-50"
              >
                {actionLoading ? 'Processing...' : 'Confirm'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
