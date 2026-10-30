export type PlanStatus = 'Draft' | 'Planned' | 'In Transit' | 'Completed';

export interface SalePlanItem {
  id: string;
  cropName: string;
  cropNameKn?: string;
  quantityQuintals: number;
  expectedHarvestDate: string;
  plannedSaleDate: string;
  targetMarket: string;
  expectedMinPrice: number;
  status: PlanStatus;
  notes?: string;
}

