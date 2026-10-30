import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  AlertCircle,
  Plus,
  Trash2,
  ArrowLeft,
  ShieldAlert,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { StatusNotice } from '../components/common/StatusNotice';
import { cropService } from '../services/cropService';
import { buyerService } from '../services/buyerService';
import { Crop } from '../types/crop';
import { BuyerProfile } from '../types/buyer';

const KARNATAKA_DISTRICTS = [
  'Bagalkote', 'Ballari', 'Belagavi', 'Bengaluru Rural', 'Bengaluru Urban',
  'Bidar', 'Chamarajanagar', 'Chikkaballapura', 'Chikkamagaluru', 'Chitradurga',
  'Dakshina Kannada', 'Davangere', 'Dharwad', 'Gadag', 'Hassan', 'Haveri',
  'Kalaburagi', 'Kodagu', 'Kolar', 'Koppal', 'Mandya', 'Mysuru', 'Raichur',
  'Ramanagara', 'Shivamogga', 'Tumakuru', 'Udupi', 'Uttara Kannada',
  'Vijayanagara', 'Vijayapura', 'Yadgir',
];

const BUYER_TYPES = [
  'Wholesale Trader',
  'FPO Aggregator',
  'Food Processor',
  'Institutional Buyer',
  'Commission Agent',
];

interface CropRow {
  crop_code: string;
  variety: string;
  minimum_quantity: string;
  maximum_quantity: string;
  quantity_unit: string;
  quality_requirements: string;
}

export const BuyerRegistrationPage: React.FC = () => {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [loading, setLoading] = useState(false);
  const [registeredBuyer, setRegisteredBuyer] = useState<BuyerProfile | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Form state
  const [businessName, setBusinessName] = useState('');
  const [buyerType, setBuyerType] = useState('Wholesale Trader');
  const [description, setDescription] = useState('');
  const [registrationNumber, setRegistrationNumber] = useState('');

  const [district, setDistrict] = useState('Mandya');
  const [taluk, setTaluk] = useState('');
  const [village, setVillage] = useState('');
  const [address, setAddress] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');

  const [publicPhone, setPublicPhone] = useState('');
  const [publicEmail, setPublicEmail] = useState('');
  const [website, setWebsite] = useState('');

  const [contactPerson, setContactPerson] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [contactEmail, setContactEmail] = useState('');

  const [docType, setDocType] = useState('APMC_LICENSE');
  const [docRef, setDocRef] = useState('');

  const [cropRows, setCropRows] = useState<CropRow[]>([
    {
      crop_code: 'ragi',
      variety: '',
      minimum_quantity: '10',
      maximum_quantity: '200',
      quantity_unit: 'Quintals',
      quality_requirements: 'Fair Average Quality (FAQ)',
    },
  ]);

  useEffect(() => {
    cropService.getCrops({ page_size: 100 })
      .then((res: any) => {
        setCrops(res.items || []);
        if (res.items && res.items.length > 0 && !cropRows[0].crop_code) {
          setCropRows([{ ...cropRows[0], crop_code: res.items[0].code }]);
        }
      })
      .catch((err: any) => console.error(err));
  }, []);

  const addCropRow = () => {
    setCropRows([
      ...cropRows,
      {
        crop_code: crops[0]?.code || 'ragi',
        variety: '',
        minimum_quantity: '',
        maximum_quantity: '',
        quantity_unit: 'Quintals',
        quality_requirements: '',
      },
    ]);
  };

  const removeCropRow = (index: number) => {
    if (cropRows.length <= 1) return;
    setCropRows(cropRows.filter((_, i) => i !== index));
  };

  const handleCropChange = (index: number, field: keyof CropRow, value: string) => {
    const updated = [...cropRows];
    updated[index][field] = value;
    setCropRows(updated);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!businessName.trim()) {
      alert('Business name is required.');
      return;
    }

    setLoading(true);
    setErrorMessage(null);

    try {
      const payload = {
        business_name: businessName.trim(),
        buyer_type: buyerType,
        description: description.trim() || undefined,
        registration_number: registrationNumber.trim() || undefined,
        state: 'Karnataka',
        district,
        taluk: taluk.trim() || undefined,
        village: village.trim() || undefined,
        address: address.trim() || undefined,
        latitude: latitude ? parseFloat(latitude) : undefined,
        longitude: longitude ? parseFloat(longitude) : undefined,
        public_phone: publicPhone.trim() || undefined,
        public_email: publicEmail.trim() || undefined,
        website: website.trim() || undefined,
        contact_person: contactPerson.trim() || undefined,
        contact_phone: contactPhone.trim() || undefined,
        contact_email: contactEmail.trim() || undefined,
        crops: cropRows.map((r) => ({
          crop_code: r.crop_code,
          variety: r.variety.trim() || undefined,
          minimum_quantity: r.minimum_quantity ? parseFloat(r.minimum_quantity) : undefined,
          maximum_quantity: r.maximum_quantity ? parseFloat(r.maximum_quantity) : undefined,
          quantity_unit: r.quantity_unit,
          quality_requirements: r.quality_requirements.trim() || undefined,
        })),
        verification_documents: docRef.trim()
          ? [
              {
                document_type: docType,
                document_reference: docRef.trim(),
              },
            ]
          : [],
      };

      const result = await buyerService.registerBuyer(payload);
      setRegisteredBuyer(result);
    } catch (err: any) {
      console.error(err);
      setErrorMessage(err?.message || 'Failed to submit buyer registration.');
    } finally {
      setLoading(false);
    }
  };

  if (registeredBuyer) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 space-y-6">
        <Card className="text-center p-8 space-y-4">
          <CheckCircle2 className="w-16 h-16 text-emerald-600 mx-auto" />
          <h2 className="text-2xl font-bold text-gray-900">
            Registration Application Submitted!
          </h2>
          <p className="text-sm text-gray-600 max-w-md mx-auto">
            Your buyer profile for <strong>{registeredBuyer.business_name}</strong> has been created with code:
          </p>
          <div className="p-3 bg-slate-100 rounded-lg inline-block font-mono font-bold text-emerald-800 text-base">
            {registeredBuyer.buyer_code}
          </div>

          <div className="p-4 bg-amber-50 border border-amber-200 rounded-lg text-left text-xs text-amber-900 space-y-1.5 mt-4">
            <div className="flex items-center gap-1.5 font-bold text-amber-800">
              <ShieldAlert className="w-4 h-4" />
              <span>Current Status: Pending Verification (ತನಿಖೆ ಬಾಕಿ ಇದೆ)</span>
            </div>
            <p>
              In accordance with Karnataka farmer protection policies, registered buyers do not appear in public verified discovery until an authorized administrative reviewer validates statutory documents (APMC Trader License / ReMS UTL / FSSAI / FPO CIN).
            </p>
          </div>

          <div className="pt-4 flex justify-center gap-4">
            <Link
              to="/buyers"
              className="px-5 py-2.5 bg-emerald-600 text-white rounded-lg text-sm font-semibold hover:bg-emerald-700"
            >
              Back to Buyer Discovery
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/buyers" className="p-1.5 text-gray-400 hover:text-gray-600 rounded-md">
          <ArrowLeft className="w-5 h-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-extrabold text-gray-900">
            Agricultural Buyer Onboarding Registration
          </h1>
          <p className="text-xs text-gray-500">
            Register your wholesale trading firm, processing mill, or FPO to discover and procure produce from Karnataka farmers.
          </p>
        </div>
      </div>

      <StatusNotice type="info" title="Verification Standard & Documentation">
        Registration is free. All applications start in <code>pending_verification</code> status. Please provide your statutory registration number (APMC License, GSTIN, FSSAI, or FPC CIN) to facilitate swift review.
      </StatusNotice>

      {errorMessage && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-sm text-red-700">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Section 1: Business Identity */}
        <Card title="1. Business Entity Details">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Business / Firm Legal Name *</label>
              <input
                type="text"
                required
                value={businessName}
                onChange={(e) => setBusinessName(e.target.value)}
                placeholder="e.g. Cauvery Agro Processors Pvt Ltd"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg focus:ring-1 focus:ring-emerald-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Buyer Classification *</label>
              <select
                value={buyerType}
                onChange={(e) => setBuyerType(e.target.value)}
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              >
                {BUYER_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Statutory Registration # (APMC / GST / FSSAI / CIN)</label>
              <input
                type="text"
                value={registrationNumber}
                onChange={(e) => setRegistrationNumber(e.target.value)}
                placeholder="e.g. APMC-MND-4412 or 29AAAAA0000A1Z5"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Brief Description / Facilities</label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="e.g. Dal mill processing 50 MT/day with cold storage"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
          </div>
        </Card>

        {/* Section 2: Physical Location */}
        <Card title="2. Karnataka Geographic Location">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">District *</label>
              <select
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              >
                {KARNATAKA_DISTRICTS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Taluk</label>
              <input
                type="text"
                value={taluk}
                onChange={(e) => setTaluk(e.target.value)}
                placeholder="e.g. Maddur"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Village / APMC Mandi Yard</label>
              <input
                type="text"
                value={village}
                onChange={(e) => setVillage(e.target.value)}
                placeholder="e.g. Shop #14, APMC Yard"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>

            <div className="sm:col-span-3">
              <label className="block text-xs font-semibold text-gray-700 mb-1">Full Physical Business Address</label>
              <textarea
                rows={2}
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="Detailed postal address..."
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Latitude (Optional)</label>
              <input
                type="number"
                step="any"
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
                placeholder="e.g. 12.5230"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Longitude (Optional)</label>
              <input
                type="number"
                step="any"
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
                placeholder="e.g. 76.8970"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
          </div>
        </Card>

        {/* Section 3: Contact Information */}
        <Card title="3. Contact Information (Public vs Internal)">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Public Business Phone (Visible to Farmers)</label>
              <input
                type="tel"
                value={publicPhone}
                onChange={(e) => setPublicPhone(e.target.value)}
                placeholder="e.g. 08232-221144"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Public Email</label>
              <input
                type="email"
                value={publicEmail}
                onChange={(e) => setPublicEmail(e.target.value)}
                placeholder="e.g. procurement@cauveryagro.com"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Website</label>
              <input
                type="url"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
                placeholder="https://..."
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Authorized Contact Person (Private)</label>
              <input
                type="text"
                value={contactPerson}
                onChange={(e) => setContactPerson(e.target.value)}
                placeholder="e.g. Suresh Kumar (Managing Director)"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Contact Phone (Private Verification)</label>
              <input
                type="tel"
                value={contactPhone}
                onChange={(e) => setContactPhone(e.target.value)}
                placeholder="10-digit mobile"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Contact Email (Private)</label>
              <input
                type="email"
                value={contactEmail}
                onChange={(e) => setContactEmail(e.target.value)}
                placeholder="suresh@cauveryagro.com"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
          </div>
        </Card>

        {/* Section 4: Purchased Commodities */}
        <Card title="4. Commodities / Crops Purchased">
          <div className="space-y-3">
            {cropRows.map((row, idx) => (
              <div key={idx} className="p-3 bg-gray-50 border border-gray-200 rounded-lg space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-gray-700">Commodity #{idx + 1}</span>
                  {cropRows.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeCropRow(idx)}
                      className="text-red-500 hover:text-red-700 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                  <div>
                    <label className="block text-[11px] text-gray-600 mb-0.5">Crop *</label>
                    <select
                      value={row.crop_code}
                      onChange={(e) => handleCropChange(idx, 'crop_code', e.target.value)}
                      className="w-full text-xs p-2 border border-gray-300 rounded bg-white"
                    >
                      {crops.map((c) => (
                        <option key={c.id} value={c.code}>{c.name}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-gray-600 mb-0.5">Variety</label>
                    <input
                      type="text"
                      value={row.variety}
                      onChange={(e) => handleCropChange(idx, 'variety', e.target.value)}
                      placeholder="e.g. Local / Jyothi"
                      className="w-full text-xs p-2 border border-gray-300 rounded bg-white"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-gray-600 mb-0.5">Min Qty (Quintals)</label>
                    <input
                      type="number"
                      step="any"
                      value={row.minimum_quantity}
                      onChange={(e) => handleCropChange(idx, 'minimum_quantity', e.target.value)}
                      placeholder="e.g. 10"
                      className="w-full text-xs p-2 border border-gray-300 rounded bg-white"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-gray-600 mb-0.5">Max Capacity (Quintals)</label>
                    <input
                      type="number"
                      step="any"
                      value={row.maximum_quantity}
                      onChange={(e) => handleCropChange(idx, 'maximum_quantity', e.target.value)}
                      placeholder="e.g. 500"
                      className="w-full text-xs p-2 border border-gray-300 rounded bg-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] text-gray-600 mb-0.5">Quality Requirements / Specifications</label>
                  <input
                    type="text"
                    value={row.quality_requirements}
                    onChange={(e) => handleCropChange(idx, 'quality_requirements', e.target.value)}
                    placeholder="e.g. Moisture <= 12%, foreign matter <= 1%"
                    className="w-full text-xs p-2 border border-gray-300 rounded bg-white"
                  />
                </div>
              </div>
            ))}

            <button
              type="button"
              onClick={addCropRow}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>+ Add Another Commodity</span>
            </button>
          </div>
        </Card>

        {/* Section 5: Verification Evidence */}
        <Card title="5. Statutory Proof / Evidence">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Document Type</label>
              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              >
                <option value="APMC_LICENSE">APMC Trader License</option>
                <option value="GST_CERTIFICATE">GST Registration Certificate</option>
                <option value="FSSAI_LICENSE">FSSAI Food Business License</option>
                <option value="FPO_CIN">FPO / FPC Certificate of Incorporation</option>
                <option value="IDENTITY_PROOF">Authorized Signatory Aadhaar / PAN</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Certificate / Registration Number Reference</label>
              <input
                type="text"
                value={docRef}
                onChange={(e) => setDocRef(e.target.value)}
                placeholder="e.g. KA-APMC-MND-4412"
                className="w-full text-xs p-2.5 border border-gray-300 rounded-lg"
              />
            </div>
          </div>
        </Card>

        <div className="flex justify-end gap-3 pt-4">
          <Link
            to="/buyers"
            className="px-5 py-2.5 text-sm font-medium text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 text-sm font-bold bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 shadow-sm disabled:opacity-50"
          >
            {loading ? 'Submitting Registration...' : 'Submit Buyer Application'}
          </button>
        </div>
      </form>
    </div>
  );
};
