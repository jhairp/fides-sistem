import React from 'react';
import { Search, X } from 'lucide-react';
import { oracion } from '../../utils/texto';
import { SelectBuscador } from './SelectBuscador';

export interface SelectFilterOption {
  label: string;
  value: string;
}

export interface SelectFilter {
  value: string;
  onChange: (value: string) => void;
  options: SelectFilterOption[];
  placeholder?: string;
}

interface FeatureSearchFiltersProps {
  searchTerm: string;
  onSearchTermChange: (value: string) => void;
  placeholder?: string;
  onSearch?: (e: React.FormEvent) => void;
  selectFilters?: SelectFilter[];
  onClear?: () => void;
}

export const FeatureSearchFilters: React.FC<FeatureSearchFiltersProps> = ({
  searchTerm,
  onSearchTermChange,
  placeholder = 'EJEMPLO: BUSCAR...',
  onSearch,
  selectFilters = [],
  onClear,
}) => {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (onSearch) {
      onSearch(e);
    }
  };

  const handleClear = () => {
    onSearchTermChange('');
    selectFilters.forEach(filter => filter.onChange(''));
    if (onClear) onClear();
  };

  return (
    <div>
      <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-gris" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => onSearchTermChange(e.target.value.toUpperCase())}
            placeholder={oracion(placeholder)}
            aria-label={oracion(placeholder)}
            className="w-full h-[46px] pl-10 pr-4 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-slate-900 dark:text-slate-100 placeholder-slate-400 text-sm font-medium"
          />
        </div>

        {selectFilters.map((filter, index) => (
          <div key={index} className="relative min-w-[150px]">
            <SelectBuscador
              value={filter.value}
              onChange={filter.onChange}
              placeholder={filter.placeholder}
              opciones={filter.options}
              className="w-full h-[46px] px-3 pr-8 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-slate-900 dark:text-slate-100 text-sm font-medium cursor-pointer"
            />
          </div>
        ))}

        <button
          type="button"
          onClick={handleClear}
          title="Limpiar todos los filtros"
          aria-label="Limpiar todos los filtros"
          className="w-[46px] h-[46px] shrink-0 rounded-lg text-azul dark:text-blue-300 hover:bg-cielo dark:hover:bg-slate-800 transition-colors flex items-center justify-center cursor-pointer"
        >
          <X className="w-5 h-5" />
        </button>
      </form>
    </div>
  );
};
