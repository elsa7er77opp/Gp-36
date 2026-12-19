function p = gp36_pvec(P)
%GP36_PVEC Pack the plant parameters into the vector used by gp36_deriv (order fixed).
p = [P.n_motors, P.R_m, P.k_m, P.T_f, P.L_m, P.r_w, P.m, P.J_wheel_eq, P.Crr, P.mu, P.g, P.Vdrop_1A, P.R_sw, P.R_batt];
end
