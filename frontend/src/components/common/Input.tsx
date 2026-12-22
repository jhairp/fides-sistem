import React, { useId } from 'react';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  autoUppercase?: boolean;
}

export const Input: React.FC<InputProps> = ({
  label,
  autoUppercase = true,
  onChange,
  className = '',
  id,
  ...props
}) => {
  const idPropio = useId();
  const campoId = id ?? idPropio;

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (autoUppercase && e.target.type === 'text') {
      e.target.value = e.target.value.toUpperCase();
    }
    if (onChange) {
      onChange(e);
    }
  };

  return (
    <div className="w-full">
      {label && (
        <label htmlFor={campoId} className="text-sm font-medium text-texto dark:text-slate-300 block mb-1.5">
          {label}
        </label>
      )}
      <input
        id={campoId}
        onChange={handleChange}
        className={`w-full h-[46px] px-3 rounded-lg bg-white dark:bg-slate-800 border border-borde-campo dark:border-slate-600 text-texto dark:text-slate-100 text-base font-medium ${className}`}
        {...props}
      />
    </div>
  );
};
