import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Send,
  MessageSquare,
  RefreshCw,
  ArrowLeft,
  User,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { StatusNotice } from '../components/common/StatusNotice';
import { enquiryService } from '../services/enquiryService';
import { FarmerEnquiry } from '../types/enquiry';

export const FarmerEnquiriesPage: React.FC = () => {
  const [farmerRef, setFarmerRef] = useState<string>('FMR-DEMO');
  const [enquiries, setEnquiries] = useState<FarmerEnquiry[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  const fetchEnquiries = async (ref: string) => {
    if (!ref.trim()) return;
    setLoading(true);
    try {
      const res = await enquiryService.listFarmerEnquiries(ref.trim(), 1);
      setEnquiries(res.items || []);
    } catch (err: any) {
      console.error(err);
      alert('Failed to retrieve enquiries: ' + (err?.message || 'Error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEnquiries(farmerRef);
  }, []);

  const handleClose = async (id: number) => {
    if (!confirm('Are you sure you want to close this enquiry?')) return;
    try {
      await enquiryService.closeEnquiry(id, undefined, farmerRef);
      await fetchEnquiries(farmerRef);
    } catch (err: any) {
      alert('Failed to close enquiry: ' + (err?.message || 'Error'));
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/buyers" className="p-1.5 text-gray-400 hover:text-gray-600 rounded-md">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-extrabold text-gray-900">
              Farmer Produce Enquiry Tracker
            </h1>
            <p className="text-xs text-gray-500 mt-0.5">
              Track your produce inquiries, view buyer indicative offers, and manage communications.
            </p>
          </div>
        </div>

        <Link
          to="/buyers"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 shadow-sm"
        >
          <Send className="w-3.5 h-3.5" />
          <span>New Buyer Enquiry</span>
        </Link>
      </div>

      <StatusNotice type="info" title="Farmer Privacy Protection">
        Your phone number is shared with buyers only when you give affirmative consent on each enquiry. All price offers from buyers are indicative and non-binding until formalized through mandi settlement.
      </StatusNotice>

      {/* Lookup Bar */}
      <Card noPadding>
        <div className="p-4 flex flex-wrap items-center justify-between gap-3 bg-gray-50/50">
          <div className="flex items-center gap-2 text-xs">
            <User className="w-4 h-4 text-gray-500" />
            <label className="font-semibold text-gray-700">Farmer Session / Reference:</label>
            <input
              type="text"
              value={farmerRef}
              onChange={(e) => setFarmerRef(e.target.value)}
              className="px-2.5 py-1 text-xs border border-gray-300 rounded-md font-mono bg-white"
            />
            <button
              onClick={() => fetchEnquiries(farmerRef)}
              className="px-3 py-1 bg-emerald-600 text-white rounded text-xs font-semibold hover:bg-emerald-700"
            >
              Load Enquiries
            </button>
          </div>

          <div className="text-xs text-gray-500">
            Total Enquiries: <span className="font-bold text-gray-900">{enquiries.length}</span>
          </div>
        </div>
      </Card>

      {/* Loading & Empty States */}
      {loading ? (
        <div className="py-16 text-center text-sm text-gray-500">
          <RefreshCw className="w-6 h-6 text-emerald-600 animate-spin mx-auto mb-2" />
          Loading your enquiries...
        </div>
      ) : enquiries.length === 0 ? (
        <Card>
          <div className="text-center py-12 space-y-3">
            <MessageSquare className="w-12 h-12 text-gray-300 mx-auto" />
            <h3 className="text-base font-bold text-gray-900">No Enquiries Found</h3>
            <p className="text-xs text-gray-500 max-w-sm mx-auto">
              You haven't submitted any enquiries under reference '{farmerRef}'. Discover nearby buyers and submit produce offers.
            </p>
            <div className="pt-2">
              <Link
                to="/buyers"
                className="px-4 py-2 bg-emerald-600 text-white rounded-lg text-xs font-semibold hover:bg-emerald-700"
              >
                Browse Karnataka Buyers
              </Link>
            </div>
          </div>
        </Card>
      ) : (
        <div className="space-y-4">
          {enquiries.map((enq) => (
            <Card key={enq.id} className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 pb-3 border-b border-gray-100">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">
                    Enquiry #{enq.id}
                  </span>
                  <span className="text-xs text-gray-400">Ref: {enq.farmer_reference}</span>
                  <span className="text-xs text-gray-400">• {new Date(enq.created_at).toLocaleDateString()}</span>
                </div>

                <div className="flex items-center gap-2">
                  <span
                    className={`px-2 py-0.5 text-xs font-semibold rounded-full ${
                      enq.enquiry_status === 'responded'
                        ? 'bg-blue-50 text-blue-700'
                        : enq.enquiry_status === 'accepted'
                        ? 'bg-emerald-50 text-emerald-700'
                        : enq.enquiry_status === 'closed'
                        ? 'bg-gray-100 text-gray-600'
                        : 'bg-amber-50 text-amber-700'
                    }`}
                  >
                    Status: {enq.enquiry_status}
                  </span>
                  {enq.enquiry_status !== 'closed' && (
                    <button
                      onClick={() => handleClose(enq.id)}
                      className="text-xs text-gray-400 hover:text-red-600 underline"
                    >
                      Close
                    </button>
                  )}
                </div>
              </div>

              {/* Enquiry Produce Details */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="font-semibold text-gray-500 block">Target Buyer</span>
                  <span className="text-gray-900 font-bold">{enq.buyer_name || `Buyer #${enq.buyer_id}`}</span>
                  <span className="text-[11px] text-gray-500 block">{enq.buyer_district}</span>
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Commodity</span>
                  <span className="text-gray-900 font-bold">{enq.crop_name || enq.crop_code}</span>
                  {enq.variety && <span className="text-[11px] text-gray-500 block">Variety: {enq.variety}</span>}
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Quantity Offered</span>
                  <span className="text-gray-900 font-bold">{enq.quantity} {enq.quantity_unit}</span>
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Expected Price</span>
                  <span className="text-gray-900 font-bold">
                    {enq.expected_price ? `₹${enq.expected_price} / ${enq.quantity_unit}` : 'Open for offer'}
                  </span>
                </div>
              </div>

              {enq.message && (
                <div className="p-2.5 bg-gray-50 rounded text-xs text-gray-700">
                  <span className="font-semibold text-gray-500">Your Note: </span>
                  {enq.message}
                </div>
              )}

              {/* Buyer Responses / Offers */}
              {enq.responses && enq.responses.length > 0 ? (
                <div className="pt-2 border-t border-gray-100 space-y-2">
                  <h4 className="text-xs font-bold text-gray-700 flex items-center gap-1.5">
                    <MessageSquare className="w-3.5 h-3.5 text-blue-600" />
                    <span>Buyer Response & Indicative Offer ({enq.responses.length})</span>
                  </h4>
                  {enq.responses.map((resp) => (
                    <div key={resp.id} className="p-3 bg-blue-50/60 border border-blue-200/80 rounded-lg space-y-1.5 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-blue-900">{resp.buyer_name || 'Buyer'}</span>
                        <span className="text-[10px] text-blue-600">{new Date(resp.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                      <p className="text-gray-800">{resp.response_message}</p>
                      {resp.offered_price && (
                        <div className="flex items-center gap-3 pt-1 text-emerald-800 font-semibold">
                          <span>Indicative Offer: ₹{resp.offered_price} {resp.price_unit}</span>
                          {resp.quantity_available && (
                            <span className="text-gray-600 font-normal">
                              (Capacity: {resp.quantity_available} Quintals)
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-[11px] text-gray-400 italic pt-1">
                  Awaiting buyer response. You will see their reply and indicative offer here.
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
