import { Injectable, signal } from '@angular/core';

export type Language = 'en' | 'fr' | 'hi';

export interface LanguageOption {
  code: Language;
  name: string;
  flag: string;
}

@Injectable({ providedIn: 'root' })
export class TranslationService {
  // Signal makes language reactive — components auto-refresh when it changes
  currentLang = signal<Language>('en');

  readonly availableLanguages: LanguageOption[] = [
    { code: 'en', name: 'English',  flag: '🇬🇧' },
    { code: 'fr', name: 'Français', flag: '🇫🇷' },
    { code: 'hi', name: 'हिन्दी',    flag: '🇮🇳' },
  ];

  private readonly translations: Record<Language, Record<string, string>> = {
    en: {
      // Header
      'app.title':            'Banking Data Platform',
      'app.subtitle':         'Real-time analytics powered by the Medallion architecture',
      'app.refresh':          '↻ Refresh',
      'app.language':         'Language',

      // KPI cards
      'kpi.active_customers':    'Active Customers',
      'kpi.active_accounts':     'Active Accounts',
      'kpi.total_transactions':  'Total Transactions',
      'kpi.lifetime_volume':     'Lifetime Volume',
      'kpi.suspicious':          '⚠ Suspicious Txns',
      'kpi.data_quality':        'Data Quality Score',

      // Segment panel
      'segment.title':         'Performance by Customer Segment',
      'segment.col.name':      'Segment',
      'segment.col.customers': 'Customers',
      'segment.col.txns':      'Transactions',
      'segment.col.volume':    'Total Volume',
      'segment.col.avg':       'Avg Txn',
      'segment.col.share':     'Volume Share',
      'segment.RETAIL':        'Retail',
      'segment.PREMIUM':       'Premium',
      'segment.BUSINESS':      'Business',
      'segment.PRIVATE':       'Private',

      // Channel panel
      'channel.title':         'Transactions by Channel',
      'channel.txns':          'transactions',
      'channel.ATM':           'ATM',
      'channel.ONLINE':        'Online',
      'channel.MOBILE':        'Mobile',
      'channel.BRANCH':        'Branch',
      'channel.POS':           'Point of Sale',

      // Suspicious panel
      'aml.title':             '⚠ Suspicious Transactions (AML Monitoring)',
      'aml.col.date':          'Date',
      'aml.col.customer':      'Customer',
      'aml.col.segment':       'Segment',
      'aml.col.amount':        'Amount',
      'aml.col.channel':       'Channel',
      'aml.col.merchant':      'Merchant',

      // Data quality panel
      'dq.title':              'Data Quality Check Results',
      'dq.col.rule':           'Rule',
      'dq.col.table':          'Table',
      'dq.col.severity':       'Severity',
      'dq.col.checked':        'Checked',
      'dq.col.passed':         'Passed',
      'dq.col.failed':         'Failed',
      'dq.col.pass_rate':      'Pass Rate',
      'dq.col.status':         'Status',

      // Footer & misc
      'footer.text':           'Built with Angular 17 + Flask + PySpark · Medallion architecture (Bronze / Silver / Gold)',
      'loading':               'Loading...',
      'error.prefix':          'Error',
    },

    fr: {
      // Header
      'app.title':            'Plateforme de Données Bancaires',
      'app.subtitle':         'Analytique en temps réel basée sur l\'architecture Médaillon',
      'app.refresh':          '↻ Actualiser',
      'app.language':         'Langue',

      // KPI cards
      'kpi.active_customers':    'Clients Actifs',
      'kpi.active_accounts':     'Comptes Actifs',
      'kpi.total_transactions':  'Total des Transactions',
      'kpi.lifetime_volume':     'Volume Total',
      'kpi.suspicious':          '⚠ Transactions Suspectes',
      'kpi.data_quality':        'Score de Qualité des Données',

      // Segment panel
      'segment.title':         'Performance par Segment de Clientèle',
      'segment.col.name':      'Segment',
      'segment.col.customers': 'Clients',
      'segment.col.txns':      'Transactions',
      'segment.col.volume':    'Volume Total',
      'segment.col.avg':       'Moy. Transaction',
      'segment.col.share':     'Part du Volume',
      'segment.RETAIL':        'Particuliers',
      'segment.PREMIUM':       'Premium',
      'segment.BUSINESS':      'Entreprises',
      'segment.PRIVATE':       'Gestion Privée',

      // Channel panel
      'channel.title':         'Transactions par Canal',
      'channel.txns':          'transactions',
      'channel.ATM':           'Guichet automatique',
      'channel.ONLINE':        'En ligne',
      'channel.MOBILE':        'Mobile',
      'channel.BRANCH':        'Succursale',
      'channel.POS':           'Point de Vente',

      // Suspicious panel
      'aml.title':             '⚠ Transactions Suspectes (Surveillance LBA)',
      'aml.col.date':          'Date',
      'aml.col.customer':      'Client',
      'aml.col.segment':       'Segment',
      'aml.col.amount':        'Montant',
      'aml.col.channel':       'Canal',
      'aml.col.merchant':      'Marchand',

      // Data quality panel
      'dq.title':              'Résultats des Contrôles de Qualité',
      'dq.col.rule':           'Règle',
      'dq.col.table':          'Table',
      'dq.col.severity':       'Sévérité',
      'dq.col.checked':        'Vérifiés',
      'dq.col.passed':         'Réussis',
      'dq.col.failed':         'Échoués',
      'dq.col.pass_rate':      'Taux de Réussite',
      'dq.col.status':         'Statut',

      // Footer & misc
      'footer.text':           'Conçu avec Angular 17 + Flask + PySpark · Architecture Médaillon (Bronze / Argent / Or)',
      'loading':               'Chargement...',
      'error.prefix':          'Erreur',
    },

    hi: {
      // Header
      'app.title':            'बैंकिंग डेटा प्लेटफ़ॉर्म',
      'app.subtitle':         'मेडैलियन आर्किटेक्चर द्वारा संचालित रीयल-टाइम एनालिटिक्स',
      'app.refresh':          '↻ रीफ़्रेश',
      'app.language':         'भाषा',

      // KPI cards
      'kpi.active_customers':    'सक्रिय ग्राहक',
      'kpi.active_accounts':     'सक्रिय खाते',
      'kpi.total_transactions':  'कुल लेन-देन',
      'kpi.lifetime_volume':     'कुल मात्रा',
      'kpi.suspicious':          '⚠ संदिग्ध लेन-देन',
      'kpi.data_quality':        'डेटा गुणवत्ता स्कोर',

      // Segment panel
      'segment.title':         'ग्राहक खंड के अनुसार प्रदर्शन',
      'segment.col.name':      'खंड',
      'segment.col.customers': 'ग्राहक',
      'segment.col.txns':      'लेन-देन',
      'segment.col.volume':    'कुल मात्रा',
      'segment.col.avg':       'औसत लेन-देन',
      'segment.col.share':     'मात्रा हिस्सा',
      'segment.RETAIL':        'खुदरा',
      'segment.PREMIUM':       'प्रीमियम',
      'segment.BUSINESS':      'व्यवसाय',
      'segment.PRIVATE':       'निजी',

      // Channel panel
      'channel.title':         'चैनल के अनुसार लेन-देन',
      'channel.txns':          'लेन-देन',
      'channel.ATM':           'एटीएम',
      'channel.ONLINE':        'ऑनलाइन',
      'channel.MOBILE':        'मोबाइल',
      'channel.BRANCH':        'शाखा',
      'channel.POS':           'पीओएस',

      // Suspicious panel
      'aml.title':             '⚠ संदिग्ध लेन-देन (AML निगरानी)',
      'aml.col.date':          'दिनांक',
      'aml.col.customer':      'ग्राहक',
      'aml.col.segment':       'खंड',
      'aml.col.amount':        'राशि',
      'aml.col.channel':       'चैनल',
      'aml.col.merchant':      'व्यापारी',

      // Data quality panel
      'dq.title':              'डेटा गुणवत्ता जाँच परिणाम',
      'dq.col.rule':           'नियम',
      'dq.col.table':          'तालिका',
      'dq.col.severity':       'गंभीरता',
      'dq.col.checked':        'जाँचे गए',
      'dq.col.passed':         'सफल',
      'dq.col.failed':         'विफल',
      'dq.col.pass_rate':      'सफलता दर',
      'dq.col.status':         'स्थिति',

      // Footer & misc
      'footer.text':           'Angular 17 + Flask + PySpark के साथ निर्मित · मेडैलियन आर्किटेक्चर (कांस्य / रजत / स्वर्ण)',
      'loading':               'लोड हो रहा है...',
      'error.prefix':          'त्रुटि',
    },
  };

  constructor() {
    // Restore user's previous choice on startup
    const saved = localStorage.getItem('preferred_language') as Language | null;
    if (saved && this.translations[saved]) {
      this.currentLang.set(saved);
    } else {
      // Auto-detect from browser
      const browserLang = navigator.language.slice(0, 2).toLowerCase();
      if (browserLang === 'fr' || browserLang === 'hi') {
        this.currentLang.set(browserLang as Language);
      }
    }
  }

  /** Look up a translation key for the current language */
  translate(key: string): string {
    const dict = this.translations[this.currentLang()];
    return dict[key] ?? key;     // Fall back to key itself if missing
  }

  /** Change language and persist the choice */
  setLanguage(lang: Language): void {
    if (this.translations[lang]) {
      this.currentLang.set(lang);
      localStorage.setItem('preferred_language', lang);
      document.documentElement.setAttribute('lang', lang);
    }
  }
}
