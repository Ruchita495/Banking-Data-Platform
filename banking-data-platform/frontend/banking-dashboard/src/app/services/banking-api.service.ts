import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

/**
 * BankingApiService — single source of truth for talking to the
 * data platform REST API. All HTTP calls live here so components
 * stay focused on rendering.
 */
@Injectable({ providedIn: 'root' })
export class BankingApiService {
  private readonly baseUrl = 'http://localhost:5000/api';

  constructor(private http: HttpClient) {}

  getKpis(): Observable<any> {
    return this.http.get(`${this.baseUrl}/kpis`);
  }

  getCustomers(limit = 50, offset = 0, segment?: string): Observable<any> {
    let url = `${this.baseUrl}/customers?limit=${limit}&offset=${offset}`;
    if (segment) url += `&segment=${segment}`;
    return this.http.get(url);
  }

  getCustomer360(customerId: string): Observable<any> {
    return this.http.get(`${this.baseUrl}/customers/${customerId}`);
  }

  getSuspiciousTransactions(): Observable<any> {
    return this.http.get(`${this.baseUrl}/transactions/suspicious`);
  }

  getByChannel(): Observable<any> {
    return this.http.get(`${this.baseUrl}/transactions/by-channel`);
  }

  getBySegment(): Observable<any> {
    return this.http.get(`${this.baseUrl}/transactions/by-segment`);
  }

  getTimeSeries(): Observable<any> {
    return this.http.get(`${this.baseUrl}/transactions/timeseries`);
  }

  getDataQuality(): Observable<any> {
    return this.http.get(`${this.baseUrl}/data-quality`);
  }

  getLineage(): Observable<any> {
    return this.http.get(`${this.baseUrl}/lineage`);
  }
}
