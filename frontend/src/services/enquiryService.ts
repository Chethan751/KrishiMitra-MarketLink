import { apiFetch } from './apiClient';
import {
  FarmerEnquiry,
  FarmerEnquiryListResponse,
  CreateEnquiryPayload,
  CreateBuyerResponsePayload,
} from '../types/enquiry';

export const enquiryService = {
  /**
   * Farmer submits an enquiry for produce purchase to a designated buyer.
   */
  async submitEnquiry(payload: CreateEnquiryPayload): Promise<FarmerEnquiry> {
    return apiFetch<FarmerEnquiry>('/enquiries', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /**
   * Farmer views their sent enquiries.
   */
  async listFarmerEnquiries(farmerReference: string, page: number = 1): Promise<FarmerEnquiryListResponse> {
    return apiFetch<FarmerEnquiryListResponse>('/enquiries/farmer', {
      params: { farmer_reference: farmerReference, page },
    });
  },

  /**
   * Buyer views their inbox of received farmer enquiries.
   */
  async listBuyerEnquiries(buyerId: number, statusFilter?: string, page: number = 1): Promise<FarmerEnquiryListResponse> {
    const params: Record<string, any> = { buyer_id: buyerId, page };
    if (statusFilter && statusFilter !== 'all') params.status_filter = statusFilter;

    return apiFetch<FarmerEnquiryListResponse>('/enquiries/buyer', { params });
  },

  /**
   * Fetch single enquiry detail.
   */
  async getEnquiryDetail(enquiryId: number, buyerId?: number, farmerRef?: string): Promise<FarmerEnquiry> {
    const params: Record<string, any> = {};
    if (buyerId) params.buyer_id = buyerId;
    if (farmerRef) params.farmer_reference = farmerRef;

    return apiFetch<FarmerEnquiry>(`/enquiries/${enquiryId}`, { params });
  },

  /**
   * Buyer responds to an enquiry with an indicative price and message.
   */
  async respondToEnquiry(enquiryId: number, buyerId: number, payload: CreateBuyerResponsePayload): Promise<FarmerEnquiry> {
    return apiFetch<FarmerEnquiry>(`/enquiries/${enquiryId}/respond?buyer_id=${buyerId}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /**
   * Accept an enquiry.
   */
  async acceptEnquiry(enquiryId: number, buyerId?: number, farmerRef?: string): Promise<FarmerEnquiry> {
    const query = buyerId ? `?buyer_id=${buyerId}` : farmerRef ? `?farmer_reference=${farmerRef}` : '';
    return apiFetch<FarmerEnquiry>(`/enquiries/${enquiryId}/accept${query}`, {
      method: 'POST',
    });
  },

  /**
   * Decline an enquiry.
   */
  async declineEnquiry(enquiryId: number, buyerId?: number, farmerRef?: string): Promise<FarmerEnquiry> {
    const query = buyerId ? `?buyer_id=${buyerId}` : farmerRef ? `?farmer_reference=${farmerRef}` : '';
    return apiFetch<FarmerEnquiry>(`/enquiries/${enquiryId}/decline${query}`, {
      method: 'POST',
    });
  },

  /**
   * Close an enquiry.
   */
  async closeEnquiry(enquiryId: number, buyerId?: number, farmerRef?: string): Promise<FarmerEnquiry> {
    const query = buyerId ? `?buyer_id=${buyerId}` : farmerRef ? `?farmer_reference=${farmerRef}` : '';
    return apiFetch<FarmerEnquiry>(`/enquiries/${enquiryId}/close${query}`, {
      method: 'POST',
    });
  },
};

