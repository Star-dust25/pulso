import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';
import { env } from '$env/dynamic/private';
import crypto from 'node:crypto';
import nodemailer from 'nodemailer';

function obtenerSecreto(): string {
	return (env.RESEND_API_KEY || env.PULSO_SECRET || '').trim();
}

function firmaValida(secreto: string, timestamp: string, cuerpoCrudo: string, firmaHex: string): boolean {
	if (!secreto || !timestamp || !firmaHex) return false;
	const ts = Number(timestamp);
	if (!Number.isFinite(ts) || Math.abs(Date.now() / 1000 - ts) > 300) {
		return false;
	}
	const esperada = crypto
		.createHmac('sha256', secreto)
		.update(`${timestamp}.${cuerpoCrudo}`, 'utf8')
		.digest('hex');

	const bufA = Buffer.from(esperada, 'utf8');
	const bufB = Buffer.from(firmaHex.trim(), 'utf8');
	if (bufA.length !== bufB.length) return false;
	return crypto.timingSafeEqual(bufA, bufB);
}

export const GET: RequestHandler = async () => {
	const secreto = obtenerSecreto();
	return json({
		ok: true,
		servicio: 'pulso-smtp-relay',
		relay_configurado: secreto.length > 0
	});
};

export const POST: RequestHandler = async ({ request }) => {
	const secreto = obtenerSecreto();
	if (!secreto) {
		return json(
			{ ok: false, error: 'Falta configurar RESEND_API_KEY en Vercel Environment Variables.' },
			{ status: 503 }
		);
	}

	const timestamp = request.headers.get('x-pulso-timestamp') || '';
	const firma = request.headers.get('x-pulso-signature') || '';
	const cuerpoCrudo = await request.text();

	if (!firmaValida(secreto, timestamp, cuerpoCrudo, firma)) {
		return json({ ok: false, error: 'Firma HMAC inválida o expirada.' }, { status: 401 });
	}

	let datos: {
		gmail_user?: string;
		gmail_app_password?: string;
		from_name?: string;
		to?: string;
		subject?: string;
		html?: string;
	};
	try {
		datos = JSON.parse(cuerpoCrudo);
	} catch {
		return json({ ok: false, error: 'JSON inválido.' }, { status: 400 });
	}

	const user = (datos.gmail_user || '').trim();
	const pass = (datos.gmail_app_password || '').replace(/\s+/g, '');
	const to = (datos.to || '').trim();
	const subject = (datos.subject || '').trim();
	const html = datos.html || '';
	const fromName = (datos.from_name || 'PULSO Alertas').trim();

	if (!user || !pass || !to || !subject || !html) {
		return json({ ok: false, error: 'Campos incompletos para despacho SMTP.' }, { status: 400 });
	}

	const transporter = nodemailer.createTransport({
		host: 'smtp.gmail.com',
		port: 465,
		secure: true,
		auth: { user, pass }
	});

	try {
		const info = await transporter.sendMail({
			from: `${fromName} <${user}>`,
			to,
			subject,
			html
		});
		return json({ ok: true, messageId: info.messageId });
	} catch (err) {
		const msg = err instanceof Error ? err.message : String(err);
		return json({ ok: false, error: msg }, { status: 502 });
	} finally {
		transporter.close();
	}
};
