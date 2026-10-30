import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  MapPin,
  Building2,
  CheckCircle2,
  AlertCircle,
  Phone,
  Mail,
  Scale,
  Send,
  Navigation,
  X,
  PlusCircle,
  ShieldCheck,
  RefreshCw,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { StatusNotice } from '../components/common/StatusNotice';
import { buyerService } from '../services/buyerService';
import { cropService } from '../services/cropService';
import { enquiryService } from '../services/enquiryService';
import { BuyerProfile, BuyerFilterState } from '../types/buyer';
import { Crop } from '../types/crop';
import { CreateEnquiryPayload } from '../types/enquiry';

const KARNATAKA_DISTRICTS = [
  'All Districts',
  'Bagalkote',
  'Ballari',
  'Belagavi',
  'Bengaluru Rural',
  'Bengaluru Urban',
  'Bidar',
  'Chamarajanagar',
  'Chikkaballapura',
  'Chikkamagaluru',
  'Chitradurga',
  'Dakshina Kannada',
  'Davangere',
  'Dharwad',
  'Gadag',
  'Hassan',
  'Haveri',
  'Kalaburagi',
  'Kodagu',
  'Kolar',
  'Koppal',
  'Mandya',
  'Mysuru',
  'Raichur',
  'Ramanagara',
  'Shivamogga',
  'Tumakuru',
  'Udupi',
  'Uttara Kannada',
  'Vijayanagara',
  'Vijayapura',
  'Yadgir',
];

const BUYER_TYPES = [
  'All Types',
  'Wholesale Trader',
  'FPO Aggregator',
  'Food Processor',
  'Institutional Buyer',
  'Commission Agent',
];

export const BuyersPage: React.FC = () => {
  const [buyers, setBuyers] = useState<BuyerProfile[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Filter state
  const [filters, setFilters] = useState<BuyerFilterState>({
    searchQuery: '',
    cropCode: 'all',
    variety: 'All Varieties',
    district: 'All Districts',
    taluk: 'All Taluks',
    businessType: 'All Types',
    verifiedOnly: true,
    useLiveLocation: false,
    radiusKm: 50,
  });

  // Modal states
  const [selectedBuyerForEnquiry, setSelectedBuyerForEnquiry] = useState<BuyerProfile | null>(null);
  const [enquirySuccess, setEnquirySuccess] = useState<string | null>(null);
  const [enquirySubmitting, setEnquirySubmitting] = useState<boolean>(false);
  const [enquiryForm, setEnquiryForm] = useState<{
    cropCode: string;
    variety: string;
    quantity: string;
    unit: string;
    expectedPrice: string;
    harvestDate: string;
    message: string;
    farmerName: string;
    farmerPhone: string;
    farmerLocation: string;
    consentStatus: boolean;
  }>({
    cropCode: '',
    variety: '',
    quantity: '',
    unit: 'Quintals',
    expectedPrice: '',
    harvestDate: '',
    message: '',
    farmerName: '',
    farmerPhone: '',
    farmerLocation: '',
    consentStatus: false,
  });

  // Comparison state
  const [compareList, setCompareList] = useState<BuyerProfile[]>([]);
  const [showCompareModal, setShowCompareModal] = useState<boolean>(false);

  // Load canonical crops once
  useEffect(() => {
    cropService.getCrops({ page_size: 100 })
      .then((data: any) => setCrops(data.items || []))
      .catch((err: any) => console.error('Failed to load crops', err));
  }, []);

  // Fetch buyers on filter change
  const fetchBuyers = async () => {
    setLoading(true);
    setError(null);
    try {
      if (filters.useLiveLocation && filters.lat !== undefined && filters.lon !== undefined) {
        const res = await buyerService.getNearbyBuyers({
          lat: filters.lat,
          lon: filters.lon,
          radius_km: filters.radiusKm || 50,
          crop_code: filters.cropCode !== 'all' ? filters.cropCode : undefined,
          district: filters.district !== 'All Districts' ? filters.district : undefined,
          buyer_type: filters.businessType !== 'All Types' ? filters.businessType : undefined,
          verified_only: filters.verifiedOnly,
          page_size: 50,
        });
        setBuyers(res.items || []);
      } else {
        const res = await buyerService.listBuyers({
          crop_code: filters.cropCode !== 'all' ? filters.cropCode : undefined,
          variety: filters.variety !== 'All Varieties' ? filters.variety : undefined,
          district: filters.district !== 'All Districts' ? filters.district : undefined,
          buyer_type: filters.businessType !== 'All Types' ? filters.businessType : undefined,
          query: filters.searchQuery.trim() || undefined,
          verified_only: filters.verifiedOnly,
          page_size: 50,
        });
        setBuyers(res.items || []);
      }
    } catch (err: any) {
      console.error('Failed to load buyers', err);
      setError(err?.message || 'Failed to retrieve buyers from server.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBuyers();
  }, [
    filters.cropCode,
    filters.variety,
    filters.district,
    filters.businessType,
    filters.verifiedOnly,
    filters.useLiveLocation,
    filters.lat,
    filters.lon,
    filters.radiusKm,
  ]);

  // Handle GPS Location toggle
  const toggleLiveLocation = () => {
    if (!filters.useLiveLocation) {
      if ('geolocation' in navigator) {
        navigator.geolocation.getCurrentPosition(
          (position) => {
            setFilters((prev) => ({
              ...prev,
              useLiveLocation: true,
              lat: position.coords.latitude,
              lon: position.coords.longitude,
            }));
          },
          () => {
            alert('Location access denied or unavailable. Please select your district manually.');
          }
        );
      } else {
        alert('Geolocation is not supported by your browser.');
      }
    } else {
      setFilters((prev) => ({
        ...prev,
        useLiveLocation: false,
        lat: undefined,
        lon: undefined,
      }));
    }
  };

  const handleOpenEnquiryModal = (buyer: BuyerProfile) => {
    setSelectedBuyerForEnquiry(buyer);
    setEnquirySuccess(null);
    setEnquiryForm({
      cropCode: buyer.crops[0]?.crop_code || (filters.cropCode !== 'all' ? filters.cropCode : 'ragi'),
      variety: buyer.crops[0]?.variety || '',
      quantity: '',
      unit: 'Quintals',
      expectedPrice: '',
      harvestDate: '',
      message: '',
      farmerName: '',
      farmerPhone: '',
      farmerLocation: filters.district !== 'All Districts' ? filters.district : '',
      consentStatus: false,
    });
  };

  const handleSubmitEnquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedBuyerForEnquiry) return;

    if (!enquiryForm.farmerName.trim()) {
      alert('Please enter your name.');
      return;
    }
    const qtyNum = parseFloat(enquiryForm.quantity);
    if (isNaN(qtyNum) || qtyNum <= 0) {
      alert('Produce quantity must be greater than zero.');
      return;
    }

    setEnquirySubmitting(true);
    try {
      const payload: CreateEnquiryPayload = {
        buyer_id: selectedBuyerForEnquiry.id,
        crop_code: enquiryForm.cropCode,
        variety: enquiryForm.variety || undefined,
        quantity: qtyNum,
        quantity_unit: enquiryForm.unit,
        expected_price: enquiryForm.expectedPrice ? parseFloat(enquiryForm.expectedPrice) : undefined,
        harvest_date: enquiryForm.harvestDate || undefined,
        message: enquiryForm.message || undefined,
        farmer_name: enquiryForm.farmerName.trim(),
        farmer_phone: enquiryForm.farmerPhone.trim() || undefined,
        farmer_location: enquiryForm.farmerLocation.trim() || undefined,
        consent_status: enquiryForm.consentStatus,
      };

      const res = await enquiryService.submitEnquiry(payload);
      setEnquirySuccess(`Enquiry #${res.id} submitted successfully! Your enquiry reference is ${res.farmer_reference}.`);
    } catch (err: any) {
      alert(`Submission failed: ${err?.message || 'Server error'}`);
    } finally {
      setEnquirySubmitting(false);
    }
  };

  const toggleCompare = (buyer: BuyerProfile) => {
    if (compareList.some((b) => b.id === buyer.id)) {
      setCompareList(compareList.filter((b) => b.id !== buyer.id));
    } else {
      if (compareList.length >= 3) {
        alert('You can compare a maximum of 3 buyers at once.');
        return;
      }
      setCompareList([...compareList, buyer]);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
              Nearby Buyers & Aggregators
            </h1>
            <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
              ಖರೀದಿದಾರರು
            </span>
          </div>
          <p className="text-sm text-gray-600 mt-1">
            Discover verified wholesale traders, APMC licensed commission agents, food processors, and FPOs across Karnataka.
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Link
            to="/buyers/register"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs sm:text-sm font-semibold rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 shadow-sm transition-colors"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Register as Buyer</span>
          </Link>
          <Link
            to="/enquiries/farmer"
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs sm:text-sm font-medium rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors"
          >
            <span>My Enquiries</span>
          </Link>
          <Link
            to="/buyers/review"
            className="inline-flex items-center gap-1 px-2.5 py-2 text-xs font-medium rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100"
            title="Administrative verification queue"
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Admin Review</span>
          </Link>
        </div>
      </div>

      {/* Honest Provenance & Methodology Notice */}
      <StatusNotice
        type="info"
        title="Authentic Karnataka Buyer Verification Policy"
      >
        KrishiMitra MarketLink displays only authenticated buyers cross-referenced with APMC trader licenses,
        Karnataka ReMS Unified Trader Licenses (UTL), and SFAC FPO registries. Registration does not grant automatic
        verification. All buyer purchase terms, quantities, and offers are self-reported or indicative until contracted.
      </StatusNotice>

      {/* Search & Filter Toolbar */}
      <Card noPadding>
        <div className="p-4 sm:p-5 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
            {/* Search Query */}
            <div className="md:col-span-4 relative">
              <label htmlFor="search-input" className="block text-xs font-semibold text-gray-700 mb-1">Search Buyers</label>
              <div className="relative">
                <input
                  id="search-input"
                  type="text"
                  value={filters.searchQuery}
                  onChange={(e) => setFilters({ ...filters, searchQuery: e.target.value })}
                  onKeyDown={(e) => e.key === 'Enter' && fetchBuyers()}
                  placeholder="Business name, yard or locality..."
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white"
                />
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
              </div>
            </div>

            {/* Crop Selector */}
            <div className="md:col-span-3">
              <label htmlFor="crop-select" className="block text-xs font-semibold text-gray-700 mb-1">Crop / Commodity</label>
              <select
                id="crop-select"
                value={filters.cropCode}
                onChange={(e) => setFilters({ ...filters, cropCode: e.target.value })}
                className="w-full py-2 px-3 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white"
              >
                <option value="all">All Crops (ಎಲ್ಲಾ ಬೆಳೆಗಳು)</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.code}>
                    {c.name} ({c.kannada_name})
                  </option>
                ))}
              </select>
            </div>

            {/* District Selector */}
            <div className="md:col-span-3">
              <label htmlFor="district-select" className="block text-xs font-semibold text-gray-700 mb-1">District</label>
              <select
                id="district-select"
                value={filters.district}
                onChange={(e) => setFilters({ ...filters, district: e.target.value })}
                className="w-full py-2 px-3 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white"
              >
                {KARNATAKA_DISTRICTS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            {/* Buyer Type */}
            <div className="md:col-span-2">
              <label htmlFor="type-select" className="block text-xs font-semibold text-gray-700 mb-1">Buyer Type</label>
              <select
                id="type-select"
                value={filters.businessType}
                onChange={(e) => setFilters({ ...filters, businessType: e.target.value })}
                className="w-full py-2 px-3 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 bg-white"
              >
                {BUYER_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Secondary Controls: Location Toggle, Verified Only, Reset */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-gray-100">
            <div className="flex flex-wrap items-center gap-4">
              {/* GPS Location Toggle */}
              <button
                type="button"
                onClick={toggleLiveLocation}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
                  filters.useLiveLocation
                    ? 'bg-emerald-50 text-emerald-800 border-emerald-300 font-semibold'
                    : 'bg-white text-gray-600 border-gray-300 hover:bg-gray-50'
                }`}
              >
                <Navigation className={`w-3.5 h-3.5 ${filters.useLiveLocation ? 'text-emerald-600' : 'text-gray-400'}`} />
                <span>
                  {filters.useLiveLocation ? 'GPS Radius Active (Straight-line Haversine)' : 'Use GPS Location'}
                </span>
              </button>

              {filters.useLiveLocation && (
                <div className="flex items-center gap-1.5 text-xs text-gray-600">
                  <span>Radius:</span>
                  <select
                    value={filters.radiusKm}
                    onChange={(e) => setFilters({ ...filters, radiusKm: Number(e.target.value) })}
                    className="border border-gray-300 rounded px-2 py-0.5 text-xs bg-white"
                  >
                    <option value={25}>25 km</option>
                    <option value={50}>50 km</option>
                    <option value={100}>100 km</option>
                    <option value={200}>200 km</option>
                  </select>
                </div>
              )}

              {/* Verified Only Toggle */}
              <label className="inline-flex items-center gap-2 cursor-pointer text-xs font-medium text-gray-700">
                <input
                  type="checkbox"
                  checked={filters.verifiedOnly}
                  onChange={(e) => setFilters({ ...filters, verifiedOnly: e.target.checked })}
                  className="rounded border-gray-300 text-emerald-600 focus:ring-emerald-500 h-4 w-4"
                />
                <span>Verified Buyers Only</span>
              </label>
            </div>

            <div className="flex items-center gap-2">
              {compareList.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowCompareModal(true)}
                  className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 bg-amber-50 text-amber-800 border border-amber-300 rounded-md hover:bg-amber-100"
                >
                  <Scale className="w-3.5 h-3.5" />
                  <span>Compare ({compareList.length})</span>
                </button>
              )}
              <button
                type="button"
                onClick={() =>
                  setFilters({
                    searchQuery: '',
                    cropCode: 'all',
                    variety: 'All Varieties',
                    district: 'All Districts',
                    taluk: 'All Taluks',
                    businessType: 'All Types',
                    verifiedOnly: true,
                    useLiveLocation: false,
                    radiusKm: 50,
                  })
                }
                className="text-xs text-gray-500 hover:text-gray-800 underline"
              >
                Reset Filters
              </button>
            </div>
          </div>
        </div>
      </Card>

      {/* Loading State */}
      {loading && (
        <div className="flex justify-center items-center py-16">
          <RefreshCw className="w-8 h-8 text-emerald-600 animate-spin" />
          <span className="ml-3 text-sm font-medium text-gray-600">Retrieving Karnataka buyers...</span>
        </div>
      )}

      {/* Error State */}
      {!loading && error && (
        <Card>
          <div className="text-center py-8">
            <AlertCircle className="w-10 h-10 text-red-500 mx-auto mb-2" />
            <h3 className="text-base font-bold text-gray-900">Failed to Load Buyers</h3>
            <p className="text-sm text-gray-600 mt-1">{error}</p>
            <button
              onClick={fetchBuyers}
              className="mt-4 px-4 py-2 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700"
            >
              Retry
            </button>
          </div>
        </Card>
      )}

      {/* Empty State */}
      {!loading && !error && buyers.length === 0 && (
        <Card>
          <EmptyState
            title="No Verified Market Buyers Found Matching Selected Filters"
            description="We strictly list verified APMC licensed traders and registered FPOs. No unverified or synthetic placeholder buyers are fabricated."
            action={
              <Link
                to="/buyers/register"
                className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 shadow-sm transition-colors"
              >
                Register as a Karnataka Buyer / Trader
              </Link>
            }
          />
        </Card>
      )}

      {/* Buyer Cards Grid */}
      {!loading && !error && buyers.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {buyers.map((buyer) => {
            const isCompared = compareList.some((b) => b.id === buyer.id);
            return (
              <Card key={buyer.id} className="flex flex-col justify-between hover:shadow-md transition-shadow">
                <div className="space-y-3">
                  {/* Card Header */}
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-base text-gray-900 leading-snug">
                        {buyer.business_name}
                      </h3>
                      {buyer.buyer_code && (
                        <p className="text-[11px] font-mono text-gray-400 mt-0.5">{buyer.buyer_code}</p>
                      )}
                    </div>
                    {buyer.is_verified ? (
                      <Badge variant="emerald" size="sm" className="shrink-0 flex items-center gap-1">
                        <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                        <span>{buyer.verification_badge || 'Verified'}</span>
                      </Badge>
                    ) : (
                      <Badge variant="amber" size="sm" className="shrink-0">
                        Self-Reported
                      </Badge>
                    )}
                  </div>

                  {/* Business Type & Location */}
                  <div className="space-y-1 text-xs text-gray-600">
                    <div className="flex items-center gap-1.5">
                      <Building2 className="w-3.5 h-3.5 text-gray-400 shrink-0" />
                      <span className="font-medium text-gray-800">{buyer.buyer_type}</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <MapPin className="w-3.5 h-3.5 text-gray-400 shrink-0" />
                      <span>
                        {buyer.taluk ? `${buyer.taluk}, ` : ''}{buyer.district}
                      </span>
                    </div>
                    {buyer.distance_km !== undefined && buyer.distance_km !== null && (
                      <div className="flex items-center gap-1.5 text-emerald-700 font-medium">
                        <Navigation className="w-3 h-3 text-emerald-600" />
                        <span>{buyer.distance_km} km straight-line distance</span>
                      </div>
                    )}
                  </div>

                  {/* Purchased Crops */}
                  <div className="pt-2 border-t border-gray-100">
                    <p className="text-[11px] font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                      Purchasing Commodities
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {buyer.crops && buyer.crops.length > 0 ? (
                        buyer.crops.map((c) => (
                          <span
                            key={c.id}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs bg-slate-50 text-slate-700 border border-slate-200"
                          >
                            <span className="font-semibold">{c.crop_name || c.crop_code}</span>
                            {c.variety && <span className="text-[10px] text-gray-500">({c.variety})</span>}
                            {c.minimum_quantity && (
                              <span className="text-[10px] text-emerald-700 ml-0.5">≥ {c.minimum_quantity} {c.quantity_unit}</span>
                            )}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-gray-400 italic">Requirements on enquiry</span>
                      )}
                    </div>
                  </div>

                  {/* Public Contact Details if published */}
                  {(buyer.public_phone || buyer.public_email) && (
                    <div className="pt-2 border-t border-gray-100 flex flex-wrap gap-3 text-xs text-gray-600">
                      {buyer.public_phone && (
                        <a
                          href={`tel:${buyer.public_phone}`}
                          className="inline-flex items-center gap-1 text-emerald-700 hover:underline font-medium"
                        >
                          <Phone className="w-3 h-3" />
                          <span>{buyer.public_phone}</span>
                        </a>
                      )}
                      {buyer.public_email && (
                        <a
                          href={`mailto:${buyer.public_email}`}
                          className="inline-flex items-center gap-1 text-blue-700 hover:underline"
                        >
                          <Mail className="w-3 h-3" />
                          <span>Email</span>
                        </a>
                      )}
                    </div>
                  )}
                </div>

                {/* Card Action Footer */}
                <div className="pt-4 mt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => toggleCompare(buyer)}
                    className={`text-xs font-medium px-2 py-1 rounded border transition-colors ${
                      isCompared
                        ? 'bg-amber-50 text-amber-900 border-amber-300'
                        : 'text-gray-600 border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    {isCompared ? '✓ Added' : '+ Compare'}
                  </button>

                  <button
                    type="button"
                    onClick={() => handleOpenEnquiryModal(buyer)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold rounded-lg bg-emerald-600 text-white hover:bg-emerald-700 shadow-sm transition-colors"
                  >
                    <Send className="w-3 h-3" />
                    <span>Send Enquiry</span>
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* ========================================================================= */}
      {/* ENQUIRY SUBMISSION MODAL */}
      {/* ========================================================================= */}
      {selectedBuyerForEnquiry && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full max-h-[90vh] overflow-y-auto p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div>
                <h3 className="text-lg font-bold text-gray-900">
                  Send Produce Enquiry
                </h3>
                <p className="text-xs text-gray-500">
                  To: <span className="font-semibold text-gray-800">{selectedBuyerForEnquiry.business_name}</span> ({selectedBuyerForEnquiry.district})
                </p>
              </div>
              <button
                onClick={() => setSelectedBuyerForEnquiry(null)}
                className="text-gray-400 hover:text-gray-600 p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {enquirySuccess ? (
              <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-lg space-y-3 text-center">
                <CheckCircle2 className="w-10 h-10 text-emerald-600 mx-auto" />
                <h4 className="font-bold text-emerald-900">Enquiry Submitted!</h4>
                <p className="text-xs text-emerald-800">{enquirySuccess}</p>
                <div className="pt-2">
                  <button
                    onClick={() => setSelectedBuyerForEnquiry(null)}
                    className="px-4 py-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-md hover:bg-emerald-700"
                  >
                    Done
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmitEnquiry} className="space-y-3.5">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Crop *</label>
                    <select
                      value={enquiryForm.cropCode}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, cropCode: e.target.value })}
                      required
                      className="w-full text-xs p-2 border border-gray-300 rounded-md focus:ring-1 focus:ring-emerald-500"
                    >
                      {crops.map((c) => (
                        <option key={c.id} value={c.code}>{c.name}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Variety (Optional)</label>
                    <input
                      type="text"
                      value={enquiryForm.variety}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, variety: e.target.value })}
                      placeholder="e.g. Local, Hybrid"
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Quantity Offered *</label>
                    <input
                      type="number"
                      step="any"
                      min="0.1"
                      value={enquiryForm.quantity}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, quantity: e.target.value })}
                      placeholder="e.g. 50"
                      required
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Unit</label>
                    <select
                      value={enquiryForm.unit}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, unit: e.target.value })}
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    >
                      <option value="Quintals">Quintals</option>
                      <option value="Tonnes">Tonnes</option>
                      <option value="Kg">Kg</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Expected Price ₹/Unit (Optional)</label>
                    <input
                      type="number"
                      step="any"
                      value={enquiryForm.expectedPrice}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, expectedPrice: e.target.value })}
                      placeholder="e.g. 2800"
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Harvest / Available Date</label>
                    <input
                      type="date"
                      value={enquiryForm.harvestDate}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, harvestDate: e.target.value })}
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Your Name *</label>
                  <input
                    type="text"
                    value={enquiryForm.farmerName}
                    onChange={(e) => setEnquiryForm({ ...enquiryForm, farmerName: e.target.value })}
                    placeholder="Enter your name"
                    required
                    className="w-full text-xs p-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Your Phone Number</label>
                    <input
                      type="tel"
                      value={enquiryForm.farmerPhone}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, farmerPhone: e.target.value })}
                      placeholder="10-digit mobile"
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Your Location (Taluk / Village)</label>
                    <input
                      type="text"
                      value={enquiryForm.farmerLocation}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, farmerLocation: e.target.value })}
                      placeholder="e.g. Maddur, Mandya"
                      className="w-full text-xs p-2 border border-gray-300 rounded-md"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Message to Buyer</label>
                  <textarea
                    rows={2}
                    value={enquiryForm.message}
                    onChange={(e) => setEnquiryForm({ ...enquiryForm, message: e.target.value })}
                    placeholder="Produce quality, moisture level, or farm pickup preferences..."
                    className="w-full text-xs p-2 border border-gray-300 rounded-md"
                  />
                </div>

                {/* Consent Checkbox */}
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-md space-y-1">
                  <label className="flex items-start gap-2 cursor-pointer text-xs text-gray-700">
                    <input
                      type="checkbox"
                      checked={enquiryForm.consentStatus}
                      onChange={(e) => setEnquiryForm({ ...enquiryForm, consentStatus: e.target.checked })}
                      className="mt-0.5 rounded border-gray-300 text-emerald-600 focus:ring-emerald-500 h-4 w-4 shrink-0"
                    />
                    <span>
                      I give affirmative consent to share my telephone number with <strong>{selectedBuyerForEnquiry.business_name}</strong> for direct purchase coordination.
                    </span>
                  </label>
                  <p className="text-[10px] text-gray-500 pl-6">
                    If unchecked, your telephone number is withheld and communications remain securely on platform.
                  </p>
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setSelectedBuyerForEnquiry(null)}
                    className="px-3 py-1.5 text-xs text-gray-600 hover:bg-gray-100 rounded-md"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={enquirySubmitting}
                    className="px-4 py-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-md hover:bg-emerald-700 disabled:opacity-50"
                  >
                    {enquirySubmitting ? 'Submitting...' : 'Send Enquiry'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* BUYER COMPARISON MODAL */}
      {/* ========================================================================= */}
      {showCompareModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <div className="bg-white rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <h3 className="text-lg font-bold text-gray-900">Compare Buyers Side-by-Side</h3>
              <button
                onClick={() => setShowCompareModal(false)}
                className="text-gray-400 hover:text-gray-600 p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {compareList.map((buyer) => (
                <div key={buyer.id} className="p-4 border rounded-lg bg-gray-50 space-y-3 text-xs">
                  <div>
                    <h4 className="font-bold text-sm text-gray-900">{buyer.business_name}</h4>
                    <p className="text-[11px] text-gray-500">{buyer.buyer_type}</p>
                  </div>
                  <div>
                    <span className="font-semibold text-gray-600">Verification: </span>
                    {buyer.is_verified ? (
                      <span className="text-emerald-700 font-medium">✓ Verified</span>
                    ) : (
                      <span className="text-amber-700 font-medium">Self-Reported</span>
                    )}
                  </div>
                  <div>
                    <span className="font-semibold text-gray-600">District: </span>
                    <span>{buyer.district}</span>
                  </div>
                  <div>
                    <span className="font-semibold text-gray-600">Purchasing Crops:</span>
                    <ul className="list-disc list-inside mt-1 space-y-0.5">
                      {buyer.crops.map((c) => (
                        <li key={c.id}>
                          {c.crop_name} {c.variety ? `(${c.variety})` : ''} - Min {c.minimum_quantity || 'Any'} {c.quantity_unit}
                        </li>
                      ))}
                    </ul>
                  </div>
                  {buyer.public_phone && (
                    <div>
                      <span className="font-semibold text-gray-600">Phone: </span>
                      <span>{buyer.public_phone}</span>
                    </div>
                  )}
                  <div className="pt-2">
                    <button
                      onClick={() => {
                        setShowCompareModal(false);
                        handleOpenEnquiryModal(buyer);
                      }}
                      className="w-full py-1 text-center font-semibold bg-emerald-600 text-white rounded hover:bg-emerald-700"
                    >
                      Enquire with this Buyer
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
