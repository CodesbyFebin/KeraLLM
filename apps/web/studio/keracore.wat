(module
  (import "env" "memory" (memory 1))
  ;; out[j] = bias[j] + sum_i(input[i] * matrix[i, j]).
  ;; Accumulate in f64 to match the supplied reference's double precision sums.
  (func (export "matvec") (param $input i32) (param $matrix i32)
    (param $bias i32) (param $out i32) (param $rows i32) (param $cols i32)
    (local $i i32) (local $j i32) (local $sum f64)
    (block $done
      (loop $column
        (br_if $done (i32.ge_u (local.get $j) (local.get $cols)))
        (local.set $sum (f64.promote_f32 (f32.load (i32.add (local.get $bias) (i32.shl (local.get $j) (i32.const 2))))))
        (local.set $i (i32.const 0))
        (block $endRow
          (loop $row
            (br_if $endRow (i32.ge_u (local.get $i) (local.get $rows)))
            (local.set $sum (f64.add (local.get $sum)
              (f64.mul
                (f64.promote_f32 (f32.load (i32.add (local.get $input) (i32.shl (local.get $i) (i32.const 2)))))
                (f64.promote_f32 (f32.load (i32.add (local.get $matrix)
                  (i32.shl (i32.add (i32.mul (local.get $i) (local.get $cols)) (local.get $j)) (i32.const 2))))))))
            (local.set $i (i32.add (local.get $i) (i32.const 1)))
            (br $row)))
        (f32.store (i32.add (local.get $out) (i32.shl (local.get $j) (i32.const 2))) (f32.demote_f64 (local.get $sum)))
        (local.set $j (i32.add (local.get $j) (i32.const 1)))
        (br $column))))
)
