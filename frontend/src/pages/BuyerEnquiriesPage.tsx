import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Inbox,
  Send,
  Phone,
  ShieldAlert,
  ArrowLeft,
  RefreshCw,
  X,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { enquiryService } from '../services/enquiryService';
import { FarmerEnquiry } from '../types/enquiry';

export const BuyerEnquiriesPage: React.FC = () => {
  const [buyerIdInput, setBuyerIdInput] = useState<number>(1);
  const [enquiries, setEnquiries] = useState<FarmerEnquiry[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [respondingEnquiry, setRespondingEnquiry] = useState<FarmerEnquiry | null>(null);

  // Response Form
  const [offerPrice, setOfferPrice] = useState<string>('');
  const [quantityAvailable, setQuantityAvailable] = useState<string>('');
  const [responseMsg, setResponseMsg] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const fetchEnquiries = async (bId: number) => {
    if (!bId) return;
    setLoading(true);
    try {
      const res = await enquiryService.listBuyerEnquiries(bId);
      setEnquiries(res.items || []);
    } catch (err: any) {
      console.error(err);
      alert('Failed to load enquiries: ' + (err?.message || 'Error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEnquiries(buyerIdInput);
  }, []);

  const handleOpenResponse = (enq: FarmerEnquiry) => {
    setRespondingEnquiry(enq);
    setOfferPrice(enq.expected_price ? String(enq.expected_price) : '');
    setQuantityAvailable(String(enq.quantity));
    setResponseMsg('We are interested in procuring your lot subject to physical quality inspection at our mandi yard.');
  };

  const handleSendResponse = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!respondingEnquiry) return;
    if (!responseMsg.trim()) {
      alert('Response message is required.');
      return;
    }

    setIsSubmitting(true);
    try {
      await enquiryService.respondToEnquiry(respondingEnquiry.id, buyerIdInput, {
        response_message: responseMsg.trim(),
        offered_price: offerPrice ? parseFloat(offerPrice) : undefined,
        quantity_available: quantityAvailable ? parseFloat(quantityAvailable) : undefined,
        response_status: 'responded',
      });
      setRespondingEnquiry(null);
      await fetchEnquiries(buyerIdInput);
    } catch (err: any) {
      alert('Failed to send response: ' + (err?.message || 'Error'));
    } finally {
      setIsSubmitting(false);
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
              Buyer Enquiry Inbox
            </h1>
            <p className="text-xs text-gray-500 mt-0.5">
              Review incoming produce offers from Karnataka farmers, inspect lot sizes, and submit indicative price offers.
            </p>
          </div>
        </div>
      </div>

      {/* Buyer Context Selector */}
      <Card noPadding>
        <div className="p-4 flex flex-wrap items-center justify-between gap-3 bg-gray-50/50">
          <div className="flex items-center gap-2 text-xs">
            <label className="font-semibold text-gray-700">Buyer Entity ID:</label>
            <input
              type="number"
              min="1"
              value={buyerIdInput}
              onChange={(e) => setBuyerIdInput(Number(e.target.value))}
              className="w-20 px-2 py-1 text-xs border border-gray-300 rounded font-mono bg-white"
            />
            <button
              onClick={() => fetchEnquiries(buyerIdInput)}
              className="px-3 py-1 bg-emerald-600 text-white rounded text-xs font-semibold hover:bg-emerald-700"
            >
              Load Inbox
            </button>
          </div>

          <div className="text-xs text-gray-500">
            Total Received: <span className="font-bold text-gray-900">{enquiries.length}</span>
          </div>
        </div>
      </Card>

      {/* Enquiries List */}
      {loading ? (
        <div className="py-16 text-center text-sm text-gray-500">
          <RefreshCw className="w-6 h-6 text-emerald-600 animate-spin mx-auto mb-2" />
          Loading buyer inbox...
        </div>
      ) : enquiries.length === 0 ? (
        <Card>
          <div className="text-center py-12 space-y-2">
            <Inbox className="w-12 h-12 text-gray-300 mx-auto" />
            <h3 className="text-base font-bold text-gray-900">No Enquiries in Inbox</h3>
            <p className="text-xs text-gray-500">
              No farmer trade enquiries have been submitted to buyer ID #{buyerIdInput} yet.
            </p>
          </div>
        </Card>
      ) : (
        <div className="space-y-4">
          {enquiries.map((enq) => (
            <Card key={enq.id} className="space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 pb-2 border-b border-gray-100">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-blue-700 bg-blue-50 px-2 py-0.5 rounded">
                    Enquiry #{enq.id}
                  </span>
                  <span className="text-xs text-gray-500">From Farmer: <strong>{enq.farmer_name}</strong></span>
                  {enq.farmer_location && (
                    <span className="text-xs text-gray-400">({enq.farmer_location})</span>
                  )}
                </div>

                <span
                  className={`px-2 py-0.5 text-xs font-semibold rounded-full ${
                    enq.enquiry_status === 'responded'
                      ? 'bg-blue-50 text-blue-700'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  {enq.enquiry_status}
                </span>
              </div>

              {/* Offer Details */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-50 p-3 rounded-lg">
                <div>
                  <span className="font-semibold text-gray-500 block">Commodity</span>
                  <span className="text-gray-900 font-bold">{enq.crop_name || enq.crop_code}</span>
                  {enq.variety && <span className="text-[11px] text-gray-500 block">Variety: {enq.variety}</span>}
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Quantity</span>
                  <span className="text-gray-900 font-bold">{enq.quantity} {enq.quantity_unit}</span>
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Expected Price</span>
                  <span className="text-gray-900 font-bold">
                    {enq.expected_price ? `₹${enq.expected_price} / ${enq.quantity_unit}` : 'Open'}
                  </span>
                </div>
                <div>
                  <span className="font-semibold text-gray-500 block">Farmer Telephone</span>
                  {enq.consent_status ? (
                    <span className="text-emerald-700 font-bold flex items-center gap-1">
                      <Phone className="w-3 h-3" />
                      <span>{enq.farmer_phone}</span>
                    </span>
                  ) : (
                    <span className="text-amber-800 text-[11px] font-medium flex items-center gap-1">
                      <ShieldAlert className="w-3 h-3 text-amber-600" />
                      <span>{enq.farmer_phone}</span>
                    </span>
                  )}
                </div>
              </div>

              {enq.message && (
                <p className="text-xs text-gray-700 italic bg-white p-2 border rounded">
                  "{enq.message}"
                </p>
              )}

              {/* Response History */}
              {enq.responses && enq.responses.length > 0 && (
                <div className="pt-2 border-t border-gray-100 space-y-1">
                  <span className="text-[11px] font-bold text-gray-500">Your Responses:</span>
                  {enq.responses.map((r) => (
                    <div key={r.id} className="text-xs p-2 bg-emerald-50/50 border border-emerald-200/60 rounded">
                      <p className="text-gray-800">{r.response_message}</p>
                      {r.offered_price && (
                        <p className="font-semibold text-emerald-800 text-[11px] mt-0.5">
                          Indicative Offer: ₹{r.offered_price} {r.price_unit}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}

              <div className="pt-2 flex justify-end">
                <button
                  type="button"
                  onClick={() => handleOpenResponse(enq)}
                  className="px-3.5 py-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 shadow-sm flex items-center gap-1.5"
                >
                  <Send className="w-3 h-3" />
                  <span>{enq.responses && enq.responses.length > 0 ? 'Send Another Offer' : 'Respond to Farmer'}</span>
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Response Dialog */}
      {respondingEnquiry && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-gray-100">
              <h3 className="font-bold text-base text-gray-900">
                Respond to Farmer {respondingEnquiry.farmer_name}
              </h3>
              <button onClick={() => setRespondingEnquiry(null)} className="p-1 text-gray-400 hover:text-gray-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSendResponse} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-gray-700 mb-1">Indicative Purchase Price (₹/Quintal)</label>
                <input
                  type="number"
                  step="any"
                  value={offerPrice}
                  onChange={(e) => setOfferPrice(e.target.value)}
                  placeholder="e.g. 2850"
                  className="w-full p-2 border border-gray-300 rounded"
                />
              </div>

              <div>
                <label className="block font-semibold text-gray-700 mb-1">Procurement Capacity (Quintals)</label>
                <input
                  type="number"
                  step="any"
                  value={quantityAvailable}
                  onChange={(e) => setQuantityAvailable(e.target.value)}
                  placeholder="e.g. 100"
                  className="w-full p-2 border border-gray-300 rounded"
                />
              </div>

              <div>
                <label className="block font-semibold text-gray-700 mb-1">Response Message *</label>
                <textarea
                  rows={3}
                  required
                  value={responseMsg}
                  onChange={(e) => setResponseMsg(e.target.value)}
                  className="w-full p-2 border border-gray-300 rounded"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setRespondingEnquiry(null)}
                  className="px-3 py-1.5 text-gray-600 hover:bg-gray-100 rounded"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-1.5 font-bold bg-emerald-600 text-white rounded hover:bg-emerald-700 disabled:opacity-50"
                >
                  {isSubmitting ? 'Sending...' : 'Send Offer'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
