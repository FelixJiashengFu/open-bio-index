import { memo } from 'react';

// A curved rachis with paired, tapering pinnae. The small blades repeat the same geometry.
function pinna(x: number, y: number, angle: number, length: number, id: number) {
  const blades = Math.ceil(length / 6);
  const bend = (t: number) => -length * t * t * 0.15;
  return (
    <g key={id} transform={'translate(' + x + ' ' + y + ') rotate(' + angle + ')'}>
      <path d={'M0 0 Q' + length / 2 + ' 0 ' + length + ' ' + bend(1)} stroke="currentColor" strokeWidth="1.1" />
      {Array.from({ length: blades * 2 }, (_, j) => {
        const t = (j + 1) / (2 * blades + 1);
        const size = length * 0.134 * Math.pow(1 - t, 0.64) * Math.min(1, 0.43 + t * 7);
        const side = j % 2 ? 1 : -1;
        return <path key={j} transform={'translate(' + length * t + ' ' + bend(t) + ') rotate(' + (-17 * t) + ') scale(' + (size / 20) + ' ' + side * size / 20 + ')'}
          d="M0 0 Q-2 8 5 13 L5 11 Q7 17 16 20 Q14 13 10 10 L13 11 Q9 3 0 0Z"
          fill="currentColor" opacity={0.74 + 0.22 * Math.sin(j * 8 + id)} />;
      })}
    </g>
  );
}

export const Figure = memo(function Figure() {
  return (
    <svg aria-hidden="true" viewBox="0 0 424 304" fill="none" className="specimen">
      <path d="M57 295 Q150 87 380 15" stroke="currentColor" strokeWidth="2.2" />
      {Array.from({ length: 33 }, (_, j) => {
        const t = 0.16 + j * 0.0257;
        const x = 57 + 186 * t + 137 * t * t, y = 295 - 416 * t + 136 * t * t;
        const angle = Math.atan2(-416 + 272 * t, 186 + 274 * t) * 180 / Math.PI;
        const length = 164 * Math.pow(1 - t, 0.82) * Math.min(1, 0.46 + j * 0.155);
        return pinna(x, y, angle + (j % 2 ? 68 : -68) * (1 - 0.52 * t), length, j);
      })}
    </svg>
  );
});
