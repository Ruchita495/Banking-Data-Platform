/**
 * Data models / interfaces that mirror the API response shapes.
 */

export interface Kpis {
  active_customers: number;
  active_accounts: number;
  total_transactions: number;
  total_volume_cad: number;
  suspicious_count: number;
  avg_data_quality: number;
}

export interface Customer {
  customer_id: string;
  full_name: string;
  customer_segment: string;
  kyc_status: string;
  province: string;
  data_quality_score: number;
  onboarding_date: string;
}

export interface Transaction {
  transaction_id: string;
  transaction_date: string;
  amount: number;
  channel: string;
  merchant_name: string;
  merchant_category: string;
  customer_name?: string;
  customer_segment?: string;
}

export interface SegmentStat {
  customer_segment: string;
  customer_count: number;
  transaction_count: number;
  total_volume: number;
  avg_transaction: number;
}

export interface ChannelStat {
  channel: string;
  count: number;
  total_amount: number;
  avg_amount: number;
}

export interface TimeSeriesPoint {
  year_month: string;
  count: number;
  volume: number;
  suspicious: number;
}

export interface DqResult {
  rule_name: string;
  table_name: string;
  severity: string;
  records_checked: number;
  records_passed: number;
  records_failed: number;
  pass_rate: number;
  status: string;
  failure_sample: string;
  check_timestamp: string;
}

export interface LineageEntry {
  target_table: string;
  target_column: string;
  source_table: string;
  source_column: string;
  transformation_logic: string;
  pipeline_name: string;
}
