import { Pipe, PipeTransform } from '@angular/core';
import { TranslationService } from '../services/translation.service';

@Pipe({
  name: 't',
  standalone: true,
  pure: false      // re-evaluate on every change detection cycle to update translations when language changes
})
export class TranslatePipe implements PipeTransform {
  constructor(private translation: TranslationService) {}

  transform(key: string): string {
    // Touch the signal so the pipe is invalidated when language changes
    this.translation.currentLang();
    return this.translation.translate(key);
  }
}
