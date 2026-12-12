// World coordinates are in metres, with positive z pointing towards the net.
export const goal = { halfWidth: 1.5, height: 2, front: 7, back: 8.04 };
export const radius = 0.094;
export const launch = { x: 0, y: 0.75, z: 0.22 };
export const lanes = { left: -1.02, center: 0, right: 1.02 };
const gravity = 9.81;

export class ThrowFlight {
  constructor(aim, saved) {
    this.position = { ...launch };
    this.angle = 0;
    this.impact = null;
    this.age = 0;
    this.saved = saved;
    this.spin = aim === 'left' ? -12 : 12;

    const target = {
      x: lanes[aim],
      y: aim === 'center' ? 1.42 : 1.22,
      z: saved ? goal.front - 0.29 : goal.back - radius,
    };
    this.contactPlane = target.z;
    const duration = (target.z - launch.z) / 12.8;
    this.velocity = {
      x: (target.x - launch.x) / duration,
      y: (target.y - launch.y) / duration + gravity * duration / 2,
      z: 12.8,
    };
  }

  advance(seconds) {
    // Small steps keep contacts stable across different frame rates.
    while (seconds > 0) {
      const step = Math.min(seconds, 1 / 240);
      this.step(step);
      seconds -= step;
    }
  }

  step(dt) {
    const { position, velocity } = this;
    this.age += dt;
    this.angle += this.spin * dt;
    position.x += velocity.x * dt;
    position.z += velocity.z * dt;
    position.y += (velocity.y - gravity * dt / 2) * dt;
    velocity.y -= gravity * dt;

    if (!this.impact && position.z >= this.contactPlane) {
      position.z = this.contactPlane;
      this.impact = { x: position.x, y: position.y, time: this.age };
      velocity.z *= this.saved ? -0.46 : -0.15;
      velocity.x = this.saved ? Math.sign(position.x || 1) * 1.3 : velocity.x * 0.15;
      velocity.y = this.saved ? 0.9 : velocity.y * 0.26;
      this.spin *= -0.51;
    }

    if (position.y <= radius) {
      position.y = radius;
      velocity.y = Math.abs(velocity.y) < 0.34 ? 0 : -velocity.y * 0.54;
      velocity.x *= 0.76;
      velocity.z *= 0.79;
      this.spin *= 0.83;
    }
  }
}
