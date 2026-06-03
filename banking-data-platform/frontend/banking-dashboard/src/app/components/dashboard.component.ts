import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { BankingApiService } from '../services/banking-api.service';
import { TranslationService } from '../services/translation.service';
import { TranslatePipe } from '../pipes/translate.pipe';
import { LanguageSelectorComponent } from './language-selector.component';
import {
  Kpis, Transaction, SegmentStat, ChannelStat,
  TimeSeriesPoint, DqResult
} from '../models/types';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, TranslatePipe, LanguageSelectorComponent],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.css']
})
export class DashboardComponent implements OnInit {
  kpis: Kpis | null = null;
  segments: SegmentStat[] = [];
  channels: ChannelStat[] = [];
  suspicious: Transaction[] = [];
  timeseries: TimeSeriesPoint[] = [];
  dqResults: DqResult[] = [];

  loading = true;
  error: string | null = null;

  constructor(
    private api: BankingApiService,
    private translation: TranslationService 
  ) {}

  ngOnInit(): void {
    this.loadAll();
  }

  loadAll(): void {
    this.loading = true;
    this.error = null;
    // Parallel API calls - no need to wait for one to finish before starting the next
    this.api.getKpis().subscribe({
      next: r => this.kpis = r,
      error: e => this.error = `KPI load failed: ${e.message}`
    });
    this.api.getBySegment().subscribe(r => this.segments = r.data);
    this.api.getByChannel().subscribe(r => this.channels = r.data);
    this.api.getSuspiciousTransactions().subscribe(r => {
      this.suspicious = r.data.slice(0, 10);
    });
    this.api.getTimeSeries().subscribe(r => this.timeseries = r.data);
    this.api.getDataQuality().subscribe(r => {
      this.dqResults = r.data;
      this.loading = false;
    });
  }

  /** Visual helper: width of a bar relative to the max value */
  barWidth(value: number, max: number): string {
    if (!max) return '0%';
    return `${(value / max) * 100}%`;
  }

  maxOf<T>(arr: T[], field: keyof T): number {
    return Math.max(...arr.map(x => Number(x[field])), 0);
  }

  /** Map app language to a BCP-47 locale for Intl formatters */
  private localeFor(lang: string): string {
    switch (lang) {
      case 'fr': return 'fr-CA';
      case 'hi': return 'hi-IN';
      default:   return 'en-CA';
    }
  }

  formatCurrency(n: number | null | undefined): string {
    if (n == null) return '$0';
    return new Intl.NumberFormat(this.localeFor(this.translation.currentLang()), {
      style: 'currency', currency: 'CAD', maximumFractionDigits: 0
    }).format(n);
  }

  formatNumber(n: number | null | undefined): string {
    if (n == null) return '0';
    return new Intl.NumberFormat(this.localeFor(this.translation.currentLang())).format(n);
  }
}
