# Controller engineering notes

APEX Lite is a standalone synchronous control and experiment process. Its
three mutually exclusive entry points share the same feedback gates and
command envelope. Autonomous uses geometric Pure Pursuit for steering and a
proportional body-forward speed error for longitudinal effort. SID replays a
prescribed command. Manual takes the most recent still-valid line from the
operator. The active mode is selected before launch.

## Coordinates and target selection

Perception publishes the centre-of-gravity (CG) pose in the configured map
frame. Its heading $\psi$ is positive counterclockwise from map +x. Body +x
points forward, body +y left, and yaw rate $r$ is positive counterclockwise.
Map axes use metres, and heading uses radians. Station is the original
unwrapped centreline progress `s_abs_m`. The front steering command $\delta$
is the equivalent road-wheel angle in radians, positive left.

Let $L$ denote wheelbase and $l_r$ the CG-to-rear-axle offset. For CG position
$p_{CG}=(x,y)$, the rear-axle position is

```text
p_rear = p_CG - l_r (cos(psi), sin(psi)).
```

The controller applies the same shift to every CSV reference point using that
sample's CSV heading. This gives a polyline of rear-axle target locations with
the original centreline station still attached to each knot. At every
release, Lite maps estimated station to rear-polyline arc length by
interpolating between adjacent knots. It advances by `lookahead_m` along
that polyline and interpolates the resulting target. The lookahead setting
is an arc length along the polyline. The steering calculation uses the
straight-line target distance.

For target displacement $(dx,dy)=p_{target}-p_{rear}$ in the map frame,
rotate into the body frame:

```text
X = cos(psi) dx + sin(psi) dy
Y = -sin(psi) dx + cos(psi) dy
d² = dx² + dy²
delta_request = atan(2 L Y / d²)
```

The ideal kinematic rear-axle arc through the target has signed curvature
$2Y/d^2$. Bicycle geometry gives $\tan\delta = L$ times this curvature.
The implementation terminates if the squared distance is at most
$10^{-12}$ m² or the target has $X\le0$. There is no reverse recovery,
obstacle avoidance, online planning or nearest-point remapping. The track
owner must ensure the CSV follows Perception's station convention and stays
inside the approved corridor.

A finite path requires the first active station to be in
`[start_station, final_station)`. Lookup and lookahead stop at the final
point. Reaching or passing the final station ends publication.
A closed path uses wrapped station and wrapped rear-arc lookup, but run
completion uses **unwrapped** progress. It terminates at initial station
plus the CSV's final station, one circuit from the start. Completion is a
command-source event. The physical vehicle can still be moving when that
event occurs.

## Native longitudinal control

The commanded pair is $u=[\delta,a_{cmd}]$, where $a_{cmd}=F_x/m$ is
total body-longitudinal force divided by mass. The effect of using a
rotating body frame follows from differentiating velocity
$v=v_x e_x+v_y e_y$ in the inertial frame. Since
$\dot e_x=r e_y$ and $\dot e_y=-r e_x$, the body's x component of
inertial acceleration at the CG is $\dot v_x-r v_y$. Newton's law therefore
gives

```text
F_x / m = dv_x/dt - r v_y
dv_x/dt = a_cmd + r v_y
```

Lite chooses the desired derivative $\dot v_x^*=K_p(v_{ref}-v_x)$ and
subtracts $r v_y$ once to request native force per mass:

```text
a_cmd = Kp * (v_ref - v_x) - r * vy
```

$K_p$ is in s⁻¹, so the proportional term and yaw correction are both in
m/s². The accepted equation is the one in Control's
[dynamic bicycle equations][dynamics]. The bridge-facing wire uses the
Ackermann `acceleration` field for this native value.
[dynamics]: https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/453c1a469973e2e2b672f93215a279977082c437/src/apex/models/vehicle/dynamic_bicycle.py

A desired derivative of the velocity's body $x$ component differs from the
derivative of scalar speed $\sqrt{v_x^2+v_y^2}$, a target velocity, and
the PWM or throttle that the actuator ultimately needs. A CG acceleration
measurement can help identify applied specific force after calibration,
gravity and bias removal, correct frame and reference-point transforms,
and treatment of relevant longitudinal forces. Agreement of units alone
does not establish that a target or sensor channel realizes $F_x/m$.

The startup push, SID effort and typed manual effort already prescribe
native $a_{cmd}$. The rotating-frame correction applies only to autonomous
proportional speed control.
In the retained kinematic simulation the plant took a derivative input,
so its test adapter added $r v_y$ back at the modeled plant boundary.
The deployed firmware-to-physical mapping is unresolved. If firmware
actually integrates the native number as $\dot v_x$, the requested
derivative is already lower by $r v_y$ in that interpretation and steering
transients can produce a speed-control discrepancy. Embedded must explain
and qualify the actual mapping before commissioning.

## Admission, limits and termination

1. The operator invokes a single source with explicit authorization. Lite
   verifies a single ROS publisher, its local process lock, the bridge
   endpoint, original fresh estimator state and valid readiness. Before
   arming, absolute estimated $v_x$ must be below 0.05 m/s.
2. In the admissible pre-arm phase Lite publishes zero steer and zero native
   effort. The operator requests arm at the bridge. The bridge independently
   checks its own starting conditions and firmware. Lite enters active mode
   only once fresh status, a fresh neutral native latch at/after the first
   neutral proposal, and an acceptable estimator state all agree. A neutral
   latch establishes a command-level anchor.
3. In autonomous mode, Lite first requests geometric steering with zero
   native effort until the confirmed steering command is within the
   configured tolerance of the magnitude-limited target. It then requests
   the fixed positive startup effort while $v_x$ is below the configured
   transition speed. The startup timer covers both phases. During tracking
   it uses the proportional law above. SID and manual begin their own
   clock and command logic at active admission, with geometric alignment reserved for autonomous mode.
4. For every active publication, steering magnitude is bounded by the
   configured symmetric envelope. Steering change is bounded relative to
   the previously transmitted steering value by
   `steering_rate_radps × min(elapsed_since_publication, 0.01 s)`. The
   native longitudinal command is clipped between the configured negative
   and positive bounds. Both values are rounded to a representable
   binary32 number inside their admissible intervals. There is no separate
   longitudinal slew limiter.
5. Positive progress to a terminal station, SID duration, manual expiry,
   operator stop, invalid feedback, lost readiness, missed control
   deadline or conflicting publisher can end the run. The transmit path
   rechecks time, freshness and the graph immediately before sending.
   When Lite stops it withdraws the command stream and requests bridge
   disarm when the service is available and a neutral proposal had already
   been sent. The bridge owns braking, watchdog and firmware stop, and an
   independent physical stop remains necessary.

Larger lookahead generally smooths steering response at the cost of
corner-cutting and slower error correction. Higher speed gain generally
reduces steady error after a fixed disturbance but can saturate, oscillate
or require an infeasible effort. The geometric law assumes usable
localization, an admissible target ahead, and adequate actuation for the
planned curvature. It does not identify tire dynamics or verify the
stability of the physical car. See [verification](VERIFICATION.md) for the
retained synthetic results and limits of the verification environment, and
[configuration](CONFIGURATION.md) for specific tuning bounds.
