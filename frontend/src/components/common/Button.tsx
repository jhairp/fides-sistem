import React from 'react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger' | 'outline';
  size?: 'sm' | 'md' | 'lg';
  children: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  children,
  className = '',
  ...props
}) => {
  const baseStyle = 'inline-flex items-center justify-center gap-2 font-semibold rounded-lg transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed';

  const secundario = 'bg-white dark:bg-slate-800 border border-linea dark:border-slate-700 hover:bg-cielo dark:hover:bg-slate-700 text-texto dark:text-slate-100';
  const variants = {
    primary: 'bg-azul hover:bg-azul-fuerte text-white',
    secondary: secundario,
    danger: 'bg-anulada hover:bg-rose-700 text-white',
    outline: secundario
  };

  const sizes = {
    sm: 'min-h-11 px-3.5 text-sm',
    md: 'min-h-12 px-5 text-base',
    lg: 'min-h-[54px] px-6 text-base'
  };

  return (
    <button
      className={`${baseStyle} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};
