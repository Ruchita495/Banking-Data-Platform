import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslationService, Language } from '../services/translation.service';

/**
 * LanguageSelectorComponent — dropdown in the header for switching language.
 */
@Component({
  selector: 'app-language-selector',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="lang-selector">
      <label for="lang-dropdown" class="lang-label">🌐</label>
      <select id="lang-dropdown"
              class="lang-dropdown"
              [value]="translation.currentLang()"
              (change)="onChange($event)"
              [attr.aria-label]="'Select language'">
        <option *ngFor="let lang of translation.availableLanguages" [value]="lang.code">
          {{ lang.flag }} {{ lang.name }}
        </option>
      </select>
    </div>
  `,
  styles: [`
    .lang-selector {
      display: flex;
      align-items: center;
      gap: 8px;
      background: white;
      border: 1px solid #e5e7eb;
      border-radius: 8px;
      padding: 6px 12px;
      box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    .lang-label {
      font-size: 18px;
      cursor: pointer;
    }
    .lang-dropdown {
      border: none;
      background: transparent;
      font-size: 14px;
      font-weight: 500;
      color: #1f2937;
      cursor: pointer;
      padding: 4px 8px;
      outline: none;
    }
    .lang-dropdown:hover { color: #1e3a8a; }
    .lang-dropdown:focus { outline: 2px solid #3b82f6; outline-offset: 2px; border-radius: 4px; }
  `]
})
export class LanguageSelectorComponent {
  constructor(public translation: TranslationService) {}

  onChange(event: Event): void {
    const select = event.target as HTMLSelectElement;
    this.translation.setLanguage(select.value as Language);
  }
}
